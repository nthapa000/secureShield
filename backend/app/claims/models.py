"""Tables owned by the claims module (MAIN_PLAN 10.5): claims and their documents."""

import uuid
from datetime import date, datetime

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Sequence,
    Text,
    Uuid,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.shared.db import Base

# CL-26-0388 is the brief's first claim number (MAIN_PLAN 10.5).
claim_no_seq = Sequence("claim_no_seq", start=388, metadata=Base.metadata)


class Claim(Base):
    """One claim on a policy; eligibility is the rules' proposal, decision is a person's."""

    __tablename__ = "claims"
    __table_args__ = (
        CheckConstraint("mode IN ('CASHLESS','REIMBURSEMENT')", name="claims_mode"),
        CheckConstraint("cause IN ('ILLNESS','ACCIDENT')", name="claims_cause"),
        CheckConstraint(
            "status IN ('INTIMATED','DOCUMENTS_COMPLETE','ELIGIBILITY_CHECK','DECIDED')",
            name="claims_status",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    claim_no: Mapped[str] = mapped_column(Text, unique=True)
    policy_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    policy_no: Mapped[str] = mapped_column(Text, index=True)
    customer_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    plan_id: Mapped[str] = mapped_column(Text)
    member_name: Mapped[str] = mapped_column(Text)
    hospital_name: Mapped[str] = mapped_column(Text)
    cause: Mapped[str] = mapped_column(Text)
    related_to_declared_condition: Mapped[bool] = mapped_column(Boolean, default=False)
    admission_date: Mapped[date] = mapped_column(Date)
    mode: Mapped[str] = mapped_column(Text)
    estimate_inr: Mapped[int] = mapped_column(BigInteger)
    room_charges_inr: Mapped[int] = mapped_column(BigInteger, default=0)
    room_days: Mapped[int] = mapped_column(Integer, default=0)
    consumables_inr: Mapped[int] = mapped_column(BigInteger, default=0)
    other_charges_inr: Mapped[int] = mapped_column(BigInteger, default=0)
    regional_median_inr: Mapped[int] = mapped_column(BigInteger)
    status: Mapped[str] = mapped_column(Text, default="INTIMATED")
    eligibility: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    required_authority: Mapped[str | None] = mapped_column(Text, nullable=True)
    decision: Mapped[str | None] = mapped_column(Text, nullable=True)
    approved_amount_inr: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    decided_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True)
    decided_role: Mapped[str | None] = mapped_column(Text, nullable=True)
    decision_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    intimated_on: Mapped[date] = mapped_column(Date)
    documents_complete_on: Mapped[date | None] = mapped_column(Date, nullable=True)
    eligibility_checked_on: Mapped[date | None] = mapped_column(Date, nullable=True)
    decided_on: Mapped[date | None] = mapped_column(Date, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class ClaimDocument(Base):
    """One required document; only the file name is kept (simulated upload)."""

    __tablename__ = "claim_documents"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    claim_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("claims.id"), index=True)
    doc_type: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(Text)
    file_name: Mapped[str | None] = mapped_column(Text, nullable=True)
    uploaded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
