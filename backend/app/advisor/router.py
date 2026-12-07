"""Advisor route (Phase 0: gateway plumbing plus a fixed answer; owner: Track B)."""

from typing import Any

from fastapi import APIRouter, Body, Depends
from sqlalchemy.orm import Session

from app.advisor import fakes  # noqa: F401  (registers the fake handler)
from app.advisor.schemas import ExtractedNeed
from app.ai_gateway.public import AiUnavailable, complete, finish_trace, start_trace
from app.shared.auth import CurrentUser, require_roles
from app.shared.db import get_session

router = APIRouter()

MAX_ADVISOR_CHARS = 1000  # brief: AI-A input cap
DISCLAIMER = (
    "Guidance only. Premiums are indicative until purchase. "
    "No plan can promise that a claim will be paid."
)
STUB_RECOMMENDATION = {
    "planId": "BG-FS",
    "insurer": "Bluecrest General",
    "planName": "Family Shield",
    "annualPremium": 21417,
    "withinBudget": True,
    "aboveBudgetBy": 0,
    "flags": [],
    "reason": "Shortest waiting period here (2 years), no co-payment, 9,800 cashless hospitals.",
}


# POST /api/ai/advisor: guard, extract with the (fake) model, answer with a fixed shortlist.
@router.post("/ai/advisor")
def advise(
    body: dict[str, Any] = Body(...),
    user: CurrentUser = Depends(require_roles("CUSTOMER")),
    session: Session = Depends(get_session),
) -> dict:
    """Return an advisor response; FALLBACK when the model is unavailable."""
    trace = start_trace(session, "advisor", user.id, body.get("message", ""), MAX_ADVISOR_CHARS)
    try:
        need = complete(
            trace, "advisor/extract_need", {"message": trace.input_masked}, ExtractedNeed, "small"
        )
    except AiUnavailable as err:
        reply = {
            "mode": "FALLBACK",
            "recommendations": [],
            "disclaimer": DISCLAIMER,
            "fallback": {"reason": err.reason, "compareUrl": "/plans", "filters": {}},
        }
        finish_trace(session, trace, output=reply, outcome="fallback")
        return reply
    reply = {
        "mode": "RECOMMEND",
        "interpretedRequirement": "Family of 3 (35, 33, 6), Pune, INR 10 lakh",
        "members": [m.age for m in need.members or []],
        "coverAmount": need.cover,
        "budget": need.budget,
        "recommendations": [STUB_RECOMMENDATION],
        "excludedPlans": [],
        "clarifyingQuestion": None,
        "notes": [],
        "disclaimer": DISCLAIMER,
        "fallback": None,
    }
    finish_trace(session, trace, output=reply, outcome="ok")
    return reply
