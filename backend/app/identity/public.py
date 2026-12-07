"""What other modules may use from identity (Phase 0 stub returns Neha, MAIN_PLAN 18.3)."""

from dataclasses import dataclass
from datetime import date
from uuid import UUID

from sqlalchemy.orm import Session

NEHA_ID = UUID("00000000-0000-4000-8000-000000000001")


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


# Stub: always Neha, 35, Pune, KYC verified, until task A2.
def get_customer(session: Session, user_id: UUID) -> CustomerSnapshot:
    """Return a snapshot of the customer."""
    return CustomerSnapshot(
        user_id=user_id,
        full_name="Neha Kulkarni",
        dob=date(1991, 3, 14),
        age=35,
        city="Pune",
        pin_code="411013",
        kyc_status="VERIFIED",
        email_masked="n***@example.com",
    )
