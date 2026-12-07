"""Policy and payment routes (Phase 0 stubs in MAIN_PLAN 9.2 shapes; owner: Track B)."""

from typing import Any

from fastapi import APIRouter, Body, Depends, Header

from app.policy.public import get_policy_context
from app.shared.auth import CurrentUser, require_roles
from app.shared.db import get_session
from app.shared.errors import AppError

router = APIRouter()

STUB_POLICY = {
    "policyNo": "POL-HF-26-004581",
    "planId": "BG-FS",
    "planName": "Family Shield",
    "insurer": "Bluecrest General",
    "coverAmount": 1000000,
    "startDate": "2026-11-26",
    "endDate": "2027-11-25",
    "coverSince": "2026-11-26",
    "premiumPaid": 23296,
    "members": [{"relation": "self", "fullName": "Neha Kulkarni"}],
    "status": "STARTS_ON",
    "statusLabel": "Starts on 26 Nov 2026",
    "freeLookEnd": "2026-12-25",
    "canCancel": True,
    "wordingVersion": "2026.1",
    "renewal": {
        "daysToRenewal": 365,
        "reminderDate": "2027-10-26",
        "renewNowAvailable": False,
        "graceEnd": "2027-12-25",
    },
}


# Stub for POST /api/payments (task B3 adds idempotency and the transaction).
@router.post("/payments")
def pay(
    body: dict[str, Any] = Body(...),
    idempotency_key: str | None = Header(default=None),
    _user: CurrentUser = Depends(require_roles("CUSTOMER")),
) -> dict:
    """Return a successful payment with the brief's policy number."""
    if not idempotency_key:
        raise AppError("IDEMPOTENCY_KEY_REQUIRED", "Missing Idempotency-Key header.", 400)
    return {
        "paymentId": "00000000-0000-4000-8000-0000000000c1",
        "status": "SUCCEEDED",
        "amount": 23296,
        "method": body.get("method", "UPI"),
        "gatewayRef": "SBX-UPI-000123",
        "policy": {
            "policyNo": "POL-HF-26-004581",
            "startDate": "2026-11-26",
            "endDate": "2027-11-25",
            "freeLookEnd": "2026-12-25",
        },
    }


# Stub for GET /api/policies.
@router.get("/policies")
def list_policies(_user: CurrentUser = Depends(require_roles("CUSTOMER"))) -> dict:
    """Return the caller's policies."""
    return {"items": [STUB_POLICY], "page": 1, "size": 20, "total": 1}


# Stub for GET /api/policies/{policyNo}; another customer's policy is 404.
@router.get("/policies/{policy_no}")
def policy_detail(
    policy_no: str,
    user: CurrentUser = Depends(require_roles("CUSTOMER")),
    session=Depends(get_session),
) -> dict:
    """Return one policy if it belongs to the caller."""
    if policy_no == STUB_POLICY["policyNo"]:
        return STUB_POLICY
    ctx = get_policy_context(session, policy_no)
    if ctx is None or ctx.customer_id != user.id:
        raise AppError("NOT_FOUND", "That policy was not found.", 404)
    return {**STUB_POLICY, "policyNo": ctx.policy_no, "planId": ctx.plan_id}


# Stub for POST /api/policies/{policyNo}/cancel (brief refund example).
@router.post("/policies/{policy_no}/cancel")
def cancel_policy(
    policy_no: str,
    body: dict[str, Any] = Body(default={}),
    _user: CurrentUser = Depends(require_roles("CUSTOMER")),
) -> dict:
    """Return the free-look cancellation result."""
    return {
        "policyNo": policy_no,
        "status": "CANCELLED",
        "cancelledOn": "2026-12-05",
        "daysInForce": 10,
        "premiumPaid": 23296,
        "riskPremium": 638,
        "refund": 22658,
        "refundReason": "Free-look cancellation, no claim: premium minus 10 days of cover.",
    }


# Stub for POST /api/policies/{policyNo}/renewal-quote.
@router.post("/policies/{policy_no}/renewal-quote")
def renewal_quote(policy_no: str, _user: CurrentUser = Depends(require_roles("CUSTOMER"))) -> dict:
    """Return a renewal quote reference."""
    return {"policyNo": policy_no, "quoteRef": "BG-FS-10L-2026-0001", "totalPayable": 23296}
