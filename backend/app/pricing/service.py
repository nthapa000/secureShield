"""Pricing database work: load rates, price a request, list plans and keep quotes."""

from datetime import timedelta
from decimal import Decimal
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.pricing import rules
from app.pricing.models import (
    Addon,
    Insurer,
    Plan,
    PricingConfig,
    Quote,
    RatingBase,
    RatingFactor,
    quote_ref_seq,
)
from app.pricing.rules import (
    AddonLine,
    MemberAge,
    NotRated,
    PlanFacts,
    PremiumBreakdown,
    QuoteSnapshot,
)
from app.shared import clock
from app.shared.errors import AppError


# Read pricing_config as a dict of text values.
def load_config(session: Session) -> dict[str, str]:
    """Return every pricing_config key and value."""
    return {row.key: row.value for row in session.scalars(select(PricingConfig))}


# Load the family factors and age bands of the rating version in force.
def load_factors(session: Session, version: str) -> tuple[dict[str, Decimal], list]:
    """Return (family key to factor, list of (min_age, max_age, factor))."""
    rows = session.scalars(select(RatingFactor).where(RatingFactor.version == version)).all()
    family = {r.key: Decimal(r.value) for r in rows if r.factor_type == "FAMILY"}
    bands = [(r.min_age, r.max_age, Decimal(r.value)) for r in rows if r.factor_type == "AGE_BAND"]
    return family, sorted(bands)


# Turn plan rows into the facts shown to customers.
def to_facts(plan: Plan, insurer_name: str) -> PlanFacts:
    """Build PlanFacts from a Plan row."""
    return PlanFacts(
        plan_id=plan.id,
        plan_name=plan.name,
        insurer=insurer_name,
        room_rent=plan.room_rent,
        copay_pct=plan.copay_pct,
        ped_wait_months=plan.ped_wait_months,
        restoration=plan.restoration,
        maternity=plan.maternity,
        maternity_covered=plan.maternity_covered,
        cashless_hospitals=plan.cashless_hospitals,
        claim_settlement_pct=plan.claim_settlement_pct,
        popular=plan.popular,
    )


# All active plans in id order of the catalogue.
def list_plans(session: Session) -> list[PlanFacts]:
    """Return every active plan."""
    query = (
        select(Plan, Insurer.name)
        .join(Insurer, Insurer.id == Plan.insurer_id)
        .where(Plan.status == "ACTIVE")
        .order_by(Plan.id)
    )
    return [to_facts(plan, name) for plan, name in session.execute(query)]


# One plan by id, or None.
def get_plan(session: Session, plan_id: str) -> PlanFacts | None:
    """Return the plan facts or None."""
    return next((plan for plan in list_plans(session) if plan.plan_id == plan_id), None)


# Price one plan for a family and cover with the chosen add-ons.
def price(
    session: Session, plan_id: str, cover: int, members: list[MemberAge], addons: list[str]
) -> PremiumBreakdown:
    """Return the breakdown; raise NotRated when the engine has no rate."""
    config = load_config(session)
    version = config["rating_version"]
    base = session.get(RatingBase, (plan_id, cover, version))
    family = rules.family_type(members)
    if base is None:
        raise NotRated("This plan is not offered at this cover amount.", "PLAN_COVER_NOT_OFFERED")
    family_factors, bands = load_factors(session, version)
    eldest = rules.eldest_age(members)
    age_factor = rules.age_factor_for(bands, eldest)
    lines = []
    for code in addons:
        addon = session.get(Addon, code)
        if addon is None:
            raise AppError("VALIDATION_ERROR", f"Unknown add-on {code}.", 422)
        lines.append(AddonLine(addon.code, addon.name, addon.price_inr))
    return rules.compute_breakdown(
        plan_id,
        cover,
        base.base_inr,
        family,
        family_factors[family],
        eldest,
        age_factor,
        Decimal(config["online_discount_pct"]),
        lines,
        Decimal(config["tax_rate_pct"]),
        version,
    )


# Price every plan; plans not offered at this cover are left out, not-rated shows a reason.
def price_all(
    session: Session, cover: int, members: list[MemberAge]
) -> list[tuple[PlanFacts, PremiumBreakdown | None, str | None]]:
    """Return (plan, breakdown or None, not-rated reason or None) for each offered plan."""
    results = []
    for plan in list_plans(session):
        try:
            results.append((plan, price(session, plan.plan_id, cover, members, []), None))
        except NotRated as error:
            if error.code == "PLAN_COVER_NOT_OFFERED":
                continue
            if error.code == "INVALID_MEMBERS":
                raise
            results.append((plan, None, error.reason))
    return results


# Save a quote with a new reference and a validity date.
def create_quote(
    session: Session,
    customer_id: UUID,
    plan_id: str,
    cover: int,
    members: list[MemberAge],
    addons: list[str],
) -> QuoteSnapshot:
    """Price, store and return a quote valid for quote_valid_days."""
    breakdown = price(session, plan_id, cover, members, addons)
    today = clock.today()
    valid_till = today + timedelta(days=int(load_config(session)["quote_valid_days"]))
    sequence = session.execute(select(quote_ref_seq.next_value())).scalar_one()
    ref = rules.quote_ref(plan_id, cover, today.year, sequence)
    session.add(
        Quote(
            quote_ref=ref,
            customer_id=customer_id,
            plan_id=plan_id,
            sum_insured=cover,
            members=[{"relation": m.relation, "age": m.age} for m in members],
            addons=addons,
            family_type=breakdown.family_type,
            eldest_age=breakdown.eldest_age,
            base_inr=breakdown.base,
            family_factor=breakdown.family_factor,
            age_factor=breakdown.age_factor,
            plan_premium_inr=breakdown.plan_premium,
            discount_inr=breakdown.discount,
            addons_inr=breakdown.addons_total,
            taxes_inr=breakdown.taxes,
            total_inr=breakdown.total,
            rating_version=breakdown.rating_version,
            valid_till=valid_till,
        )
    )
    return QuoteSnapshot(ref, customer_id, plan_id, cover, members, addons, breakdown, valid_till)


# Fetch a saved quote only for its owner (anyone else gets None, shown as 404).
def get_quote(session: Session, quote_ref: str, customer_id: UUID) -> QuoteSnapshot | None:
    """Return the owner's quote, re-priced from the stored members, or None."""
    quote = session.scalar(
        select(Quote).where(Quote.quote_ref == quote_ref, Quote.customer_id == customer_id)
    )
    if quote is None:
        return None
    members = [MemberAge(m["relation"], m["age"]) for m in quote.members]
    breakdown = price(session, quote.plan_id, quote.sum_insured, members, quote.addons)
    return QuoteSnapshot(
        quote.quote_ref,
        customer_id,
        quote.plan_id,
        quote.sum_insured,
        members,
        quote.addons,
        breakdown,
        quote.valid_till,
    )


# Number of saved quotes (used by tests and stats).
def count_quotes(session: Session) -> int:
    """Return how many quotes exist."""
    return session.scalar(select(func.count()).select_from(Quote)) or 0
