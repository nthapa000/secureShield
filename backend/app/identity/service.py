"""Identity database work: registration, login with lockout, KYC and profile reads."""

import hashlib
import hmac
import os
from datetime import date, timedelta
from uuid import UUID

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.identity import rules
from app.identity.models import CustomerProfile, PinRange, User
from app.platform.public import queue_email, write_audit
from app.shared import clock
from app.shared.errors import AppError
from app.shared.masking import mask_email, mask_mobile, mask_pan

MAX_FAILED_LOGINS = 5  # brief: lock after 5 wrong passwords
LOCK_MINUTES = 15
GENERIC_LOGIN_ERROR = "Email, mobile or password is incorrect."
NONCE_BYTES = 12
password_hasher = PasswordHasher()


# Hash a password with argon2 (salted).
def hash_password(password: str) -> str:
    """Return the argon2 hash."""
    return password_hasher.hash(password)


# AES-256-GCM key made from the secret, so any dev string works (MAIN_PLAN 8.5).
def pan_key() -> bytes:
    """Return the 32-byte PAN encryption key."""
    return hashlib.sha256(get_settings().pan_encryption_secret.encode()).digest()


# Encrypt the PAN as nonce + ciphertext.
def encrypt_pan(pan: str) -> bytes:
    """Return the encrypted PAN."""
    nonce = os.urandom(NONCE_BYTES)
    return nonce + AESGCM(pan_key()).encrypt(nonce, pan.encode(), None)


# Keyed hash used only to detect a PAN registered twice.
def pan_hash(pan: str) -> str:
    """Return the HMAC-SHA256 of the PAN."""
    return hmac.new(
        get_settings().pan_hash_secret.encode(), pan.encode(), hashlib.sha256
    ).hexdigest()


# City from the stored PIN ranges.
def city_for(session: Session, pin: str) -> str:
    """Look up the city for a PIN."""
    ranges = [(r.city, r.pin_from, r.pin_to) for r in session.scalars(select(PinRange))]
    return rules.city_for_pin(pin, ranges)


# Create the account, profile, audit row and welcome email in the caller's transaction.
def create_customer(session: Session, data: dict, kyc_status: str = "PENDING") -> User:
    """Insert a customer; the role is always CUSTOMER whatever the payload says."""
    pan = data["pan"].strip().upper()
    now = clock.now()
    user = User(
        email=data["email"].strip().lower(),
        mobile=data["mobile"],
        password_hash=hash_password(data["password"]),
        role="CUSTOMER",
    )
    session.add(user)
    session.flush()
    session.add(
        CustomerProfile(
            user_id=user.id,
            full_name=data["fullName"].strip(),
            dob=data["dob_date"],
            pan_encrypted=encrypt_pan(pan),
            pan_masked=mask_pan(pan),
            pan_hash=pan_hash(pan),
            pin_code=data["pinCode"],
            city=city_for(session, data["pinCode"]),
            kyc_status=kyc_status,
            consent_terms_at=now,
            consent_kyc_at=now,
            renewal_reminders=bool(data.get("consentRenewalReminders")),
        )
    )
    return user


# Refuse a second account with the same email, mobile or PAN.
def check_duplicates(session: Session, data: dict) -> None:
    """Raise 409 EMAIL_EXISTS, MOBILE_EXISTS or PAN_EXISTS."""
    email = data["email"].strip().lower()
    if session.scalar(select(User.id).where(User.email == email)):
        raise AppError("EMAIL_EXISTS", "An account with this email already exists.", 409)
    if session.scalar(select(User.id).where(User.mobile == data["mobile"])):
        raise AppError("MOBILE_EXISTS", "An account with this mobile number already exists.", 409)
    hashed = pan_hash(data["pan"].strip().upper())
    if session.scalar(select(CustomerProfile.user_id).where(CustomerProfile.pan_hash == hashed)):
        raise AppError("PAN_EXISTS", "An account with this PAN already exists.", 409)


# Full registration: validate, check duplicates, store, audit, email.
def register(session: Session, data: dict) -> tuple[User, CustomerProfile]:
    """Register a customer and return the user and profile."""
    errors = rules.validate_registration(data, clock.today())
    if errors:
        fields = [{"field": e.field, "code": e.code, "message": e.message} for e in errors]
        raise AppError(
            "VALIDATION_ERROR", "Please correct the highlighted fields.", 422, {"fields": fields}
        )
    data = {**data, "dob_date": date.fromisoformat(data["dob"])}
    check_duplicates(session, data)
    user = create_customer(session, data)
    write_audit(
        session,
        actor_id=user.id,
        actor_role="CUSTOMER",
        action="CUSTOMER_REGISTERED",
        entity="user",
        entity_id=str(user.id),
        details={"pan": mask_pan(data["pan"].upper())},
    )
    queue_email(
        session,
        user_id=user.id,
        subject="Welcome to SecureShield",
        body="Your account is created. Verify your KYC to buy a policy.",
    )
    session.flush()
    return user, session.get(CustomerProfile, user.id)


# Find an account by email (any case, spaces trimmed) or by mobile.
def find_login(session: Session, identifier: str) -> User | None:
    """Return the user for an email or mobile identifier."""
    value = identifier.strip()
    return session.scalar(
        select(User).where(or_(User.email == value.lower(), User.mobile == value))
    )


# Check password and lockout; any failure gives one generic message.
def login(session: Session, identifier: str, password: str) -> User:
    """Return the user, or raise 401 INVALID_CREDENTIALS or 423 ACCOUNT_LOCKED."""
    user = find_login(session, identifier)
    invalid = AppError("INVALID_CREDENTIALS", GENERIC_LOGIN_ERROR, 401)
    if user is None or user.status != "ACTIVE":
        raise invalid
    now = clock.now()
    if user.locked_until and user.locked_until > now:
        raise AppError("ACCOUNT_LOCKED", "Too many attempts. Try again in 15 minutes.", 423)
    try:
        password_hasher.verify(user.password_hash, password)
    except VerifyMismatchError:
        user.failed_logins += 1
        if user.failed_logins >= MAX_FAILED_LOGINS:
            user.locked_until = now + timedelta(minutes=LOCK_MINUTES)
            user.failed_logins = 0
            session.commit()
            raise AppError(
                "ACCOUNT_LOCKED", "Too many attempts. Try again in 15 minutes.", 423
            ) from None
        session.commit()
        raise invalid from None
    user.failed_logins, user.locked_until = 0, None
    return user


# Simulated KYC: a well-formed PAN and a name are enough to verify.
def verify_kyc(session: Session, user_id: UUID) -> CustomerProfile:
    """Set the customer's KYC status to VERIFIED and audit it."""
    profile = session.get(CustomerProfile, user_id)
    if profile is None:
        raise AppError("NOT_FOUND", "Customer profile not found.", 404)
    profile.kyc_status = "VERIFIED"
    write_audit(
        session,
        actor_id=user_id,
        actor_role="CUSTOMER",
        action="KYC_VERIFIED",
        entity="customer",
        entity_id=str(user_id),
        details={"pan": profile.pan_masked},
    )
    return profile


# Profile fields shown to the customer (always masked).
def profile_view(user: User, profile: CustomerProfile | None) -> dict:
    """Build the user JSON of MAIN_PLAN 9.2."""
    view = {
        "id": str(user.id),
        "role": user.role,
        "email": user.email,
        "fullName": profile.full_name if profile else user.email,
    }
    if profile:
        view |= {
            "mobileMasked": mask_mobile(user.mobile or ""),
            "panMasked": profile.pan_masked,
            "kycStatus": profile.kyc_status,
            "mobileVerified": profile.mobile_verified,
            "city": profile.city,
            "emailMasked": mask_email(user.email),
        }
    return view
