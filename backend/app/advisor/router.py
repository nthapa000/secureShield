"""Advisor route: POST /api/ai/advisor (MAIN_PLAN 12a.3). Thin: auth, profile, then the service."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.advisor.routing import Profile
from app.advisor.schemas import AdvisorRequest
from app.advisor.service import advise
from app.identity.public import get_customer
from app.shared.auth import CurrentUser, require_roles
from app.shared.db import get_session

router = APIRouter()


# Customers only; the profile gives age and city so the advisor does not ask for them.
@router.post("/ai/advisor")
def advisor(
    body: AdvisorRequest,
    user: CurrentUser = Depends(require_roles("CUSTOMER")),
    session: Session = Depends(get_session, scope="function"),
) -> dict:
    """Return the advisor response; FALLBACK when the model is unavailable."""
    customer = get_customer(session, user.id)
    profile = Profile(age=customer.age, city=customer.city)
    return advise(session, user.id, body.message, profile)
