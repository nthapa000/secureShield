"""Tables owned by identity (MAIN_PLAN 10.1): users, customer profiles, OTP codes, PIN ranges."""

import uuid
from datetime import date, datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    LargeBinary,
    Text,
    Uuid,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.shared.db import Base

ROLES = ("CUSTOMER", "CLAIMS_OFFICER", "SENIOR_CLAIMS_MANAGER", "UNDERWRITER", "ADMIN")


class User(Base):
    """A login account of any role."""

    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint(
            "role in ('CUSTOMER','CLAIMS_OFFICER','SENIOR_CLAIMS_MANAGER','UNDERWRITER','ADMIN')"
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    email: Mapped[str] = mapped_column(Text, unique=True)
    mobile: Mapped[str | None] = mapped_column(Text, unique=True, nullable=True)
    password_hash: Mapped[str] = mapped_column(Text)
    role: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(Text, default="ACTIVE")
    failed_logins: Mapped[int] = mapped_column(Integer, default=0)
    locked_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class CustomerProfile(Base):
    """A customer's KYC details; the PAN is stored encrypted, masked and hashed."""

    __tablename__ = "customer_profiles"

    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), primary_key=True)
    full_name: Mapped[str] = mapped_column(Text)
    dob: Mapped[date] = mapped_column(Date)
    pan_encrypted: Mapped[bytes] = mapped_column(LargeBinary)
    pan_masked: Mapped[str] = mapped_column(Text)
    pan_hash: Mapped[str] = mapped_column(Text, unique=True)
    pin_code: Mapped[str] = mapped_column(Text)
    city: Mapped[str] = mapped_column(Text)
    kyc_status: Mapped[str] = mapped_column(Text, default="PENDING")
    mobile_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    consent_terms_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    consent_kyc_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    renewal_reminders: Mapped[bool] = mapped_column(Boolean, default=False)


class OtpCode(Base):
    """A simulated one-time code (hashed), used by the OTP flow (task A5)."""

    __tablename__ = "otp_codes"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"))
    code_hash: Mapped[str] = mapped_column(Text)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class PinRange(Base):
    """A PIN code range and the city it belongs to (from the dataset's cities table)."""

    __tablename__ = "pin_ranges"

    city: Mapped[str] = mapped_column(Text, primary_key=True)
    pin_from: Mapped[int] = mapped_column(Integer)
    pin_to: Mapped[int] = mapped_column(Integer)
