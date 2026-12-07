"""What other modules may use from pricing.

Phase 0 stub: returns the brief's Family Shield 10 lakh breakdown and the four 10 lakh
premiums (MAIN_PLAN 18.3). Task A6 replaces it with the real engine.
"""

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from uuid import UUID

from sqlalchemy.orm import Session


class NotRated(Exception):
    """The engine has no rate for this family or cover."""

    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


@dataclass
class MemberAge:
    """One insured member: relation and age in years."""

    relation: str
    age: int


@dataclass
class AddonLine:
    """One chosen add-on and its price."""

    code: str
    name: str
    price: int


@dataclass
class PremiumBreakdown:
    """Every number of one premium (MAIN_PLAN 12.1)."""

    plan_id: str
    cover: int
    family_type: str
    eldest_age: int
    base: int
    family_factor: Decimal
    age_factor: Decimal
    plan_premium: int
    discount: int
    addons: list[AddonLine]
    addons_total: int
    tax_rate_pct: Decimal
    taxes: int
    total: int
    monthly: int
    rating_version: str


@dataclass
class PlanFacts:
    """Plan features shown on the plans and compare pages."""

    plan_id: str
    plan_name: str
    insurer: str
    room_rent: str
    copay_pct: int
    ped_wait_months: int
    restoration: str
    maternity: str
    maternity_covered: bool
    cashless_hospitals: int
    claim_settlement_pct: int
    popular: bool


@dataclass
class QuoteSnapshot:
    """A saved quote."""

    quote_ref: str
    customer_id: UUID
    plan_id: str
    cover: int
    members: list[MemberAge]
    addons: list[str]
    breakdown: PremiumBreakdown
    valid_till: date
    extra: dict = field(default_factory=dict)


# Stub values; the first four numbers are the brief's expected premiums.
STUB_PLANS = [
    PlanFacts(
        "OR-CB",
        "Care Basic",
        "Orion Insurance",
        "Up to Rs 5,000 a day",
        10,
        36,
        "Once a year",
        "Not covered",
        False,
        8200,
        92,
        False,
    ),
    PlanFacts(
        "OR-CP",
        "Care Plus",
        "Orion Insurance",
        "Single private room",
        0,
        36,
        "Once a year",
        "Not covered",
        False,
        8200,
        93,
        False,
    ),
    PlanFacts(
        "BG-FS",
        "Family Shield",
        "Bluecrest General",
        "Any room",
        0,
        24,
        "Once a year",
        "Not covered",
        False,
        9800,
        96,
        True,
    ),
    PlanFacts(
        "HL-PH",
        "Premier Health",
        "Harbor Life",
        "Any room",
        0,
        12,
        "Unlimited",
        "After 2 years, up to Rs 50,000",
        True,
        11000,
        97,
        False,
    ),
]
STUB_PREMIUMS = {"OR-CB": 14883, "OR-CP": 19239, "BG-FS": 21417, "HL-PH": 27951}
STUB_ADDONS = {
    "CRITICAL_ILLNESS": ("Critical illness", 2300),
    "PERSONAL_ACCIDENT": ("Personal accident", 650),
}
STUB_DISCOUNT_PCT = Decimal("5.00")


# Stub breakdown: Family Shield 10 lakh, 2 adults + 1 child; add-ons change the total.
def price(
    session: Session, plan_id: str, cover: int, members: list[MemberAge], addons: list[str]
) -> PremiumBreakdown:
    """Return a breakdown whose numbers match the brief for BG-FS."""
    plan_premium = STUB_PREMIUMS.get(plan_id, STUB_PREMIUMS["BG-FS"])
    discount = int(plan_premium * STUB_DISCOUNT_PCT / 100 + Decimal("0.5"))
    lines = [AddonLine(code, *STUB_ADDONS[code]) for code in addons if code in STUB_ADDONS]
    addons_total = sum(line.price for line in lines)
    total = plan_premium - discount + addons_total
    return PremiumBreakdown(
        plan_id=plan_id,
        cover=cover,
        family_type="2A1C",
        eldest_age=35,
        base=11800,
        family_factor=Decimal("1.65"),
        age_factor=Decimal("1.10"),
        plan_premium=plan_premium,
        discount=discount,
        addons=lines,
        addons_total=addons_total,
        tax_rate_pct=Decimal("0.00"),
        taxes=0,
        total=total,
        monthly=int(Decimal(total) / 12 + Decimal("0.5")),
        rating_version="2026.1",
    )


# Stub: every plan with its fixed premium.
def price_all(
    session: Session, cover: int, members: list[MemberAge]
) -> list[tuple[PlanFacts, PremiumBreakdown | None, str | None]]:
    """Return (plan, breakdown, not_rated_reason) for each plan."""
    return [(plan, price(session, plan.plan_id, cover, members, []), None) for plan in STUB_PLANS]


# Stub: the four plans.
def list_plans(session: Session) -> list[PlanFacts]:
    """Return every plan."""
    return list(STUB_PLANS)


# Stub: find one plan by id.
def get_plan(session: Session, plan_id: str) -> PlanFacts | None:
    """Return the plan or None."""
    return next((plan for plan in STUB_PLANS if plan.plan_id == plan_id), None)


# Stub: a saved quote is not stored yet, so nothing is found.
def get_quote(session: Session, quote_ref: str, customer_id: UUID) -> QuoteSnapshot | None:
    """Return the customer's quote or None."""
    return None


# Stub: builds a quote in memory with the brief's example reference.
def create_quote(
    session: Session,
    customer_id: UUID,
    plan_id: str,
    cover: int,
    members: list[MemberAge],
    addons: list[str],
) -> QuoteSnapshot:
    """Create a quote (Phase 0: not stored)."""
    return QuoteSnapshot(
        quote_ref="BG-FS-10L-2026-0001",
        customer_id=customer_id,
        plan_id=plan_id,
        cover=cover,
        members=members,
        addons=addons,
        breakdown=price(session, plan_id, cover, members, addons),
        valid_till=date(2026, 12, 2),
    )
