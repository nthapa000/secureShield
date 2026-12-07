"""Identity routes: register, login, profile, KYC and OTP stubs (MAIN_PLAN 9.1)."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.config import get_settings
from app.identity import service
from app.identity.models import CustomerProfile, User
from app.identity.schemas import LoginRequest, OtpVerifyRequest, RegisterRequest
from app.shared.auth import CurrentUser, create_access_token, current_user, require_roles
from app.shared.db import get_session
from app.shared.errors import AppError

router = APIRouter()


# Token plus profile, the body of register and login.
def session_body(user: User, profile: CustomerProfile | None) -> dict:
    """Build the sign-in response."""
    token = create_access_token(user.id, user.role, user.email)
    return {
        "user": service.profile_view(user, profile),
        "accessToken": token,
        "expiresIn": get_settings().jwt_ttl_minutes * 60,
    }


# POST /api/auth/register: create the customer and sign them in.
@router.post("/auth/register", status_code=201)
def register(body: RegisterRequest, session: Session = Depends(get_session, scope="function")) -> dict:
    """Register a customer (role is always CUSTOMER)."""
    user, profile = service.register(session, body.model_dump(by_alias=True))
    return session_body(user, profile)


# POST /api/auth/login: email or mobile plus password.
@router.post("/auth/login")
def login(body: LoginRequest, session: Session = Depends(get_session, scope="function")) -> dict:
    """Sign in and return a token."""
    user = service.login(session, body.login, body.password)
    return session_body(user, session.get(CustomerProfile, user.id))


# GET /api/me: the caller's own masked profile.
@router.get("/me")
def me(user: CurrentUser = Depends(current_user), session: Session = Depends(get_session, scope="function")) -> dict:
    """Return the caller's profile."""
    account = session.get(User, user.id)
    if account is None:
        raise AppError("UNAUTHENTICATED", "Please sign in to continue.", 401)
    return service.profile_view(account, session.get(CustomerProfile, user.id))


# POST /api/kyc/verify: simulated KYC check.
@router.post("/kyc/verify")
def kyc_verify(
    user: CurrentUser = Depends(require_roles("CUSTOMER")), session: Session = Depends(get_session, scope="function")
) -> dict:
    """Mark the customer's KYC as verified."""
    return {"kycStatus": service.verify_kyc(session, user.id).kyc_status}


# POST /api/auth/otp/send: stub until task A5 (SHOULD).
@router.post("/auth/otp/send")
def otp_send(_user: CurrentUser = Depends(require_roles("CUSTOMER"))) -> dict:
    """Pretend an OTP was sent."""
    return {"sent": True, "expiresInSeconds": 300}


# POST /api/auth/otp/verify: stub until task A5 (SHOULD).
@router.post("/auth/otp/verify")
def otp_verify(
    body: OtpVerifyRequest, _user: CurrentUser = Depends(require_roles("CUSTOMER"))
) -> dict:
    """Pretend the OTP was correct."""
    return {"mobileVerified": True}
