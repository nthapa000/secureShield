"""What other modules may use from identity: a masked snapshot of a customer."""

from dataclasses import dataclass
from datetime import date
from uuid import UUID

from sqlalchemy.orm import Session

from app.identity import rules
from app.identity.models import CustomerProfile, User
from app.shared import clock
from app.shared.errors import AppError
from app.shared.masking import mask_email


@dataclass
class CustomerSnapshot:
    """The few customer facts other modules need (never PAN or mobile)."""

    user_id: UUID
    full_name: str
    dob: date
    age: int
    city: str
    pin_code: str
    kyc_status: str
    email_masked: str


# Read a customer's facts; unknown ids are a 404.
def get_customer(session: Session, user_id: UUID) -> CustomerSnapshot:
    """Return the snapshot of a customer."""
    profile = session.get(CustomerProfile, user_id)
    user = session.get(User, user_id)
    if profile is None or user is None:
        raise AppError("NOT_FOUND", "Customer not found.", 404)
    return CustomerSnapshot(
        user_id=user_id,
        full_name=profile.full_name,
        dob=profile.dob,
        age=rules.age_on(profile.dob, clock.today()),
        city=profile.city,
        pin_code=profile.pin_code,
        kyc_status=profile.kyc_status,
        email_masked=mask_email(user.email),
    )
