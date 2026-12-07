"""Payment and policy routes (MAIN_PLAN 9.1, 9.2). Thin: auth and validation, then services."""

from uuid import UUID

from fastapi import APIRouter, Body, Depends, Header, Query
from sqlalchemy.orm import Session

from app.policy import service, views
from app.policy.schemas import CancelOut, CancelRequest, PaymentRequest, PolicyOut, RenewalQuoteOut
from app.shared.auth import CurrentUser, require_roles
from app.shared.db import get_session
from app.shared.errors import AppError

router = APIRouter()
MAX_PAGE_SIZE = 50


# The Idempotency-Key header must be a UUID (the browser makes one per Pay session).
def checked_key(idempotency_key: str | None) -> str:
    """Return the key or raise 400 IDEMPOTENCY_KEY_REQUIRED."""
    try:
        return str(UUID(idempotency_key or ""))
    except ValueError:
        raise AppError(
            "IDEMPOTENCY_KEY_REQUIRED", "A valid Idempotency-Key header is required.", 400
        ) from None


# POST /api/payments: pay once, issue once.
@router.post("/payments")
def pay(
    body: PaymentRequest,
    idempotency_key: str | None = Header(default=None),
    user: CurrentUser = Depends(require_roles("CUSTOMER")),
    session: Session = Depends(get_session, scope="function"),
) -> dict:
    """Charge the sandbox and issue the policy on success."""
    return service.pay(session, user, checked_key(idempotency_key), body)


# GET /api/policies: the caller's policies.
@router.get("/policies")
def list_policies(
    page: int = Query(default=1, ge=1),
    size: int = Query(default=20, ge=1, le=MAX_PAGE_SIZE),
    user: CurrentUser = Depends(require_roles("CUSTOMER")),
    session: Session = Depends(get_session, scope="function"),
) -> dict:
    """Return a page of the caller's policies."""
    return views.list_own(session, user, page, size)


# GET /api/policies/{policyNo}: owner only (404 otherwise).
@router.get("/policies/{policy_no}", response_model=PolicyOut)
def policy_detail(
    policy_no: str,
    user: CurrentUser = Depends(require_roles("CUSTOMER")),
    session: Session = Depends(get_session, scope="function"),
) -> PolicyOut:
    """Return one of the caller's policies."""
    return views.to_out(session, service.own_policy(session, user, policy_no))


# POST /api/policies/{policyNo}/cancel: free-look cancellation.
@router.post("/policies/{policy_no}/cancel", response_model=CancelOut)
def cancel_policy(
    policy_no: str,
    body: CancelRequest = Body(default_factory=CancelRequest),
    user: CurrentUser = Depends(require_roles("CUSTOMER")),
    session: Session = Depends(get_session, scope="function"),
) -> CancelOut:
    """Cancel within free-look and return the refund."""
    return service.cancel(session, user, policy_no, body.reason)


# POST /api/policies/{policyNo}/renewal-quote.
@router.post("/policies/{policy_no}/renewal-quote", response_model=RenewalQuoteOut)
def renewal_quote(
    policy_no: str,
    user: CurrentUser = Depends(require_roles("CUSTOMER")),
    session: Session = Depends(get_session, scope="function"),
) -> RenewalQuoteOut:
    """Return a renewal quote reference."""
    return service.renewal_quote(session, user, policy_no)
