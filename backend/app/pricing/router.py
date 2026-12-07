"""Pricing routes: plans, compare and quotes (MAIN_PLAN 9.1)."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.platform.public import queue_email
from app.pricing import service
from app.pricing.rules import MemberAge, NotRated, PlanFacts
from app.pricing.schemas import (
    PlanItemOut,
    QuoteRequest,
    SavedQuoteOut,
    breakdown_out,
    plan_item,
)
from app.shared import clock
from app.shared.api_model import Page
from app.shared.auth import CurrentUser, require_roles
from app.shared.db import get_session
from app.shared.errors import AppError

router = APIRouter()

MAX_COMPARE_PLANS = 3
OFFERED_COVERS = (500000, 1000000, 2000000)
RELATIONS = ("self", "spouse", "son", "daughter")
FILTERS = {"no_copay", "short_wait", "maternity"}
SHORT_WAIT_MONTHS = 24  # "short wait" means a PED waiting period of 24 months or less (brief)


# Turn "self:35,spouse:33" into MemberAge objects (422 on bad input).
def parse_members(text: str) -> list[MemberAge]:
    """Parse the members query value."""
    members = []
    for item in text.split(","):
        relation, _, age = item.partition(":")
        if relation not in RELATIONS or not age.isdigit():
            raise AppError("VALIDATION_ERROR", "Members must look like self:35,spouse:33.", 422)
        members.append(MemberAge(relation, int(age)))
    return members


# Check the cover is one we rate.
def check_cover(cover: int) -> None:
    """Raise 422 unless cover is 5, 10 or 20 lakh."""
    if cover not in OFFERED_COVERS:
        raise AppError("VALIDATION_ERROR", "Cover must be 5, 10 or 20 lakh.", 422)


# Map an engine refusal to the shared error codes.
def raise_not_rated(error: NotRated) -> None:
    """Turn NotRated into a 422 VALIDATION_ERROR or NOT_RATED."""
    code = "VALIDATION_ERROR" if error.code == "INVALID_MEMBERS" else "NOT_RATED"
    raise AppError(code, error.reason, 422)


# True when a plan passes every requested filter.
def passes_filters(plan: PlanFacts, filters: set[str]) -> bool:
    """Apply no_copay, short_wait and maternity."""
    checks = {
        "no_copay": plan.copay_pct == 0,
        "short_wait": plan.ped_wait_months <= SHORT_WAIT_MONTHS,
        "maternity": plan.maternity_covered,
    }
    return all(checks[name] for name in filters)


# Sort key for premium (asc), wait (asc) and csr (desc); unrated plans go last.
def sort_key(sort: str):
    """Return a key function for the chosen sort."""
    if sort == "wait":
        return lambda item: (item.features.ped_wait_months, item.annual_premium or 0)
    if sort == "csr":
        return lambda item: (-item.features.claim_settlement_pct, item.annual_premium or 0)
    return lambda item: (item.annual_premium is None, item.annual_premium or 0)


# GET /api/plans: every offered plan priced by the engine, filtered and sorted.
@router.get("/plans", response_model=Page[PlanItemOut])
def plans(
    members: str,
    cover: int,
    pin: str | None = None,
    sort: str = Query("premium", pattern="^(premium|wait|csr)$"),
    filter: str | None = None,
    session: Session = Depends(get_session, scope="function"),
) -> Page[PlanItemOut]:
    """List plans with the engine premium."""
    check_cover(cover)
    wanted = set(filter.split(",")) if filter else set()
    if not wanted <= FILTERS:
        raise AppError("VALIDATION_ERROR", "Unknown filter.", 422)
    try:
        rows = service.price_all(session, cover, parse_members(members))
    except NotRated as error:
        raise_not_rated(error)
    items = [plan_item(*row) for row in rows if passes_filters(row[0], wanted)]
    items.sort(key=sort_key(sort))
    return Page(items=items, page=1, size=len(items) or 1, total=len(items))


# GET /api/plans/compare: up to 3 plans side by side; premium only with members and cover.
@router.get("/plans/compare")
def compare(
    ids: str,
    members: str | None = None,
    cover: int | None = None,
    session: Session = Depends(get_session, scope="function"),
) -> dict:
    """Return the compare table for the given plan ids."""
    plan_ids = ids.split(",")
    if len(plan_ids) > MAX_COMPARE_PLANS:
        raise AppError("VALIDATION_ERROR", "You can compare up to 3 plans.", 422)
    items = []
    for plan_id in plan_ids:
        plan = service.get_plan(session, plan_id)
        if plan is None:
            raise AppError("NOT_FOUND", f"Plan {plan_id} was not found.", 404)
        breakdown, reason = None, None
        if members and cover:
            check_cover(cover)
            try:
                breakdown = service.price(session, plan_id, cover, parse_members(members), [])
            except NotRated as error:
                reason = error.reason
        items.append(plan_item(plan, breakdown, reason).model_dump(by_alias=True))
    return {"items": items}


# POST /api/quotes/preview: full breakdown, no login.
@router.post("/quotes/preview")
def preview(body: QuoteRequest, session: Session = Depends(get_session, scope="function")) -> dict:
    """Return the premium breakdown for a request."""
    check_cover(body.cover_amount)
    members = [MemberAge(m.relation, m.age) for m in body.members]
    try:
        breakdown = service.price(session, body.plan_id, body.cover_amount, members, body.addons)
    except NotRated as error:
        raise_not_rated(error)
    return breakdown_out(breakdown)


# POST /api/quotes: save a quote for the signed-in customer and email its reference.
@router.post("/quotes", status_code=201, response_model=SavedQuoteOut)
def save_quote(
    body: QuoteRequest,
    user: CurrentUser = Depends(require_roles("CUSTOMER")),
    session: Session = Depends(get_session, scope="function"),
) -> dict:
    """Store the quote and return it with its reference."""
    check_cover(body.cover_amount)
    members = [MemberAge(m.relation, m.age) for m in body.members]
    try:
        quote = service.create_quote(
            session, user.id, body.plan_id, body.cover_amount, members, body.addons
        )
    except NotRated as error:
        raise_not_rated(error)
    queue_email(
        session,
        user_id=user.id,
        subject=f"Your quote {quote.quote_ref}",
        body=f"Total payable Rs {quote.breakdown.total:,}. Valid till {quote.valid_till}.",
    )
    return {
        **breakdown_out(quote.breakdown),
        "quoteRef": quote.quote_ref,
        "validTill": quote.valid_till.isoformat(),
    }


# GET /api/quotes/{quoteRef}: owner only; expired quotes stay readable with expired true.
@router.get("/quotes/{quote_ref}", response_model=SavedQuoteOut)
def get_saved_quote(
    quote_ref: str,
    user: CurrentUser = Depends(require_roles("CUSTOMER")),
    session: Session = Depends(get_session, scope="function"),
) -> dict:
    """Return the caller's saved quote."""
    quote = service.get_quote(session, quote_ref, user.id)
    if quote is None:
        raise AppError("NOT_FOUND", "That quote was not found.", 404)
    return {
        **breakdown_out(quote.breakdown),
        "quoteRef": quote.quote_ref,
        "validTill": quote.valid_till.isoformat(),
        "expired": quote.valid_till < clock.today(),
    }
