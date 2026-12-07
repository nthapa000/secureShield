"""Pricing routes (Phase 0: answers come from the stub public.py in MAIN_PLAN 9.2 shapes)."""

from typing import Any

from fastapi import APIRouter, Body, Depends
from sqlalchemy.orm import Session

from app.pricing import public as pricing
from app.shared.auth import CurrentUser, require_roles
from app.shared.db import get_session
from app.shared.errors import AppError

router = APIRouter()

MAX_COMPARE_PLANS = 3


# Turn "self:35,spouse:33" into MemberAge objects.
def parse_members(members: str) -> list[pricing.MemberAge]:
    """Parse the members query value."""
    try:
        return [
            pricing.MemberAge(r, int(a))
            for r, a in (item.split(":") for item in members.split(","))
        ]
    except ValueError:
        raise AppError(
            "VALIDATION_ERROR", "Members must look like self:35,spouse:33.", 422
        ) from None


# Shape one plan the way the plans and compare pages expect.
def plan_item(plan: pricing.PlanFacts, breakdown: pricing.PremiumBreakdown | None) -> dict:
    """Build one item of the plans response."""
    return {
        "planId": plan.plan_id,
        "planName": plan.plan_name,
        "insurer": plan.insurer,
        "popular": plan.popular,
        "annualPremium": breakdown.plan_premium if breakdown else None,
        "rated": breakdown is not None,
        "notRatedReason": None,
        "features": {
            "roomRent": plan.room_rent,
            "copayPct": plan.copay_pct,
            "pedWaitMonths": plan.ped_wait_months,
            "restoration": plan.restoration,
            "maternity": plan.maternity,
            "cashlessHospitals": plan.cashless_hospitals,
            "claimSettlementPct": plan.claim_settlement_pct,
        },
    }


# Shape a breakdown with factors as strings (no float in JSON).
def breakdown_body(b: pricing.PremiumBreakdown) -> dict:
    """Build the quote preview response."""
    return {
        "planId": b.plan_id,
        "coverAmount": b.cover,
        "familyType": b.family_type,
        "eldestAge": b.eldest_age,
        "basePremium": b.base,
        "familyFactor": str(b.family_factor),
        "ageFactor": str(b.age_factor),
        "planPremium": b.plan_premium,
        "discountPct": "5.00",
        "discount": b.discount,
        "addons": [{"code": a.code, "name": a.name, "price": a.price} for a in b.addons],
        "addonsTotal": b.addons_total,
        "taxRatePct": str(b.tax_rate_pct),
        "taxes": b.taxes,
        "totalPayable": b.total,
        "monthlyEquivalent": b.monthly,
        "ratingVersion": b.rating_version,
    }


# GET /api/plans (stub: no filter or sort yet, task A7).
@router.get("/plans")
def plans(
    members: str,
    cover: int,
    session: Session = Depends(get_session),
    pin: str | None = None,
    sort: str = "premium",
    filter: str | None = None,
) -> dict:
    """List plans with the engine premium."""
    rows = pricing.price_all(session, cover, parse_members(members))
    items = [plan_item(plan, breakdown) for plan, breakdown, _ in rows]
    return {"items": items, "page": 1, "size": 20, "total": len(items)}


# GET /api/plans/compare (stub).
@router.get("/plans/compare")
def compare(
    ids: str,
    members: str | None = None,
    cover: int | None = None,
    session: Session = Depends(get_session),
) -> dict:
    """Return up to 3 plans side by side."""
    wanted = ids.split(",")
    if len(wanted) > MAX_COMPARE_PLANS:
        raise AppError("VALIDATION_ERROR", "You can compare up to 3 plans.", 422)
    items = []
    for plan_id in wanted:
        plan = pricing.get_plan(session, plan_id)
        if plan is None:
            raise AppError("NOT_FOUND", f"Plan {plan_id} was not found.", 404)
        breakdown = pricing.price(session, plan_id, cover, [], []) if members and cover else None
        items.append(plan_item(plan, breakdown))
    return {"items": items}


# POST /api/quotes/preview (stub).
@router.post("/quotes/preview")
def preview(body: dict[str, Any] = Body(...), session: Session = Depends(get_session)) -> dict:
    """Return the full breakdown."""
    members = [pricing.MemberAge(m["relation"], m["age"]) for m in body.get("members", [])]
    breakdown = pricing.price(
        session,
        body.get("planId", "BG-FS"),
        body.get("coverAmount", 1000000),
        members,
        body.get("addons", []),
    )
    return breakdown_body(breakdown)


# POST /api/quotes (stub: not stored yet).
@router.post("/quotes", status_code=201)
def save_quote(
    body: dict[str, Any] = Body(...),
    user: CurrentUser = Depends(require_roles("CUSTOMER")),
    session: Session = Depends(get_session),
) -> dict:
    """Save a quote and return its reference."""
    members = [pricing.MemberAge(m["relation"], m["age"]) for m in body.get("members", [])]
    quote = pricing.create_quote(
        session,
        user.id,
        body.get("planId", "BG-FS"),
        body.get("coverAmount", 1000000),
        members,
        body.get("addons", []),
    )
    return {
        **breakdown_body(quote.breakdown),
        "quoteRef": quote.quote_ref,
        "validTill": quote.valid_till.isoformat(),
    }


# GET /api/quotes/{quoteRef} (stub: not stored yet, so always 404).
@router.get("/quotes/{quote_ref}")
def get_saved_quote(
    quote_ref: str,
    user: CurrentUser = Depends(require_roles("CUSTOMER")),
    session: Session = Depends(get_session),
) -> dict:
    """Return a saved quote owned by the caller."""
    quote = pricing.get_quote(session, quote_ref, user.id)
    if quote is None:
        raise AppError("NOT_FOUND", "That quote was not found.", 404)
    return breakdown_body(quote.breakdown)
