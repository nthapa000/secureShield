"""Identity routes (Phase 0 stubs: fixed answers in the MAIN_PLAN 9.2 shapes)."""

from typing import Any

from fastapi import APIRouter, Body, Depends

from app.identity.public import NEHA_ID
from app.shared.auth import CurrentUser, create_access_token, current_user

router = APIRouter()

NEHA_USER = {
    "id": str(NEHA_ID),
    "role": "CUSTOMER",
    "fullName": "Neha Kulkarni",
    "email": "neha.kulkarni@example.com",
    "mobileMasked": "98******10",
    "panMasked": "ABCDE****F",
    "kycStatus": "PENDING",
    "mobileVerified": False,
    "city": "Pune",
}


# Stub: returns Neha with a real token so the frontend can sign in.
def _session_for_neha(kyc_status: str = "PENDING") -> dict:
    """Build the token + user body shared by register and login."""
    token = create_access_token(NEHA_ID, "CUSTOMER", "neha.kulkarni@example.com")
    return {"user": {**NEHA_USER, "kycStatus": kyc_status}, "accessToken": token, "expiresIn": 3600}


# Stub for POST /api/auth/register (task A2 replaces it).
@router.post("/auth/register", status_code=201)
def register(body: dict[str, Any] = Body(...)) -> dict:
    """Pretend to register Neha."""
    return _session_for_neha()


# Stub for POST /api/auth/login (task A3 replaces it).
@router.post("/auth/login")
def login(body: dict[str, Any] = Body(...)) -> dict:
    """Pretend to log in Neha."""
    return _session_for_neha("VERIFIED")


# Stub for GET /api/me.
@router.get("/me")
def me(user: CurrentUser = Depends(current_user)) -> dict:
    """Return the fixed profile."""
    return {**NEHA_USER, "kycStatus": "VERIFIED", "role": user.role}


# Stub for POST /api/kyc/verify.
@router.post("/kyc/verify")
def kyc_verify(_user: CurrentUser = Depends(current_user)) -> dict:
    """Pretend KYC passed."""
    return {"kycStatus": "VERIFIED"}


# Stub for POST /api/auth/otp/send.
@router.post("/auth/otp/send")
def otp_send(_user: CurrentUser = Depends(current_user)) -> dict:
    """Pretend an OTP was sent."""
    return {"sent": True, "expiresInSeconds": 300}


# Stub for POST /api/auth/otp/verify.
@router.post("/auth/otp/verify")
def otp_verify(
    body: dict[str, Any] = Body(...), _user: CurrentUser = Depends(current_user)
) -> dict:
    """Pretend the OTP was correct."""
    return {"mobileVerified": True}
