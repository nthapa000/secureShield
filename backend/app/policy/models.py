"""Tables owned by the policy module (MAIN_PLAN 10.4): payments, policies, cancellations."""

import uuid
from datetime import date, datetime

from sqlalchemy import (
    BigInteger,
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

# POL-HF-26-004581 is the first number issued live (brief); seed policies use their own numbers.
policy_no_seq = Sequence("policy_no_seq", start=4581, metadata=Base.metadata)
gateway_ref_seq = Sequence("gateway_ref_seq", start=123, metadata=Base.metadata)


class Payment(Base):
    """One sandbox payment attempt; the stored response is replayed for the same key."""

    __tablename__ = "payments"
    __table_args__ = (
        CheckConstraint("method IN ('UPI','CARD','NETBANKING')", name="payments_method"),
        CheckConstraint("status IN ('SUCCEEDED','FAILED')", name="payments_status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    proposal_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    customer_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    idempotency_key: Mapped[str] = mapped_column(Text, unique=True)
    request_hash: Mapped[str] = mapped_column(Text)
    method: Mapped[str] = mapped_column(Text)
    amount_inr: Mapped[int] = mapped_column(BigInteger)
    status: Mapped[str] = mapped_column(Text)
    gateway_ref: Mapped[str | None] = mapped_column(Text, unique=True, nullable=True)
    failure_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    response: Mapped[dict] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Policy(Base):
    """An issued policy; proposal_id UNIQUE means one proposal can issue only once."""

    __tablename__ = "policies"
    __table_args__ = (CheckConstraint("state IN ('ISSUED','CANCELLED')", name="policies_state"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    policy_no: Mapped[str] = mapped_column(Text, unique=True)
    proposal_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, unique=True, nullable=True)
    customer_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    plan_id: Mapped[str] = mapped_column(Text)
    sum_insured: Mapped[int] = mapped_column(BigInteger)
    start_date: Mapped[date] = mapped_column(Date)
    end_date: Mapped[date] = mapped_column(Date)
    cover_since: Mapped[date] = mapped_column(Date)
    free_look_end: Mapped[date] = mapped_column(Date)
    premium_paid_inr: Mapped[int] = mapped_column(BigInteger)
    state: Mapped[str] = mapped_column(Text, default="ISSUED")
    wording_version: Mapped[str] = mapped_column(Text)
    renewal_of_policy_no: Mapped[str | None] = mapped_column(Text, nullable=True)
    nominee: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    issued_on: Mapped[date] = mapped_column(Date)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class PolicyMember(Base):
    """A person covered by a policy."""

    __tablename__ = "policy_members"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    policy_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("policies.id"), index=True)
    relation: Mapped[str] = mapped_column(Text)
    full_name: Mapped[str] = mapped_column(Text)
    dob: Mapped[date] = mapped_column(Date)


class Cancellation(Base):
    """A free-look cancellation and its refund."""

    __tablename__ = "cancellations"

    policy_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("policies.id"), primary_key=True)
    cancelled_on: Mapped[date] = mapped_column(Date)
    days_in_force: Mapped[int] = mapped_column(Integer)
    risk_premium_inr: Mapped[int] = mapped_column(BigInteger)
    refund_inr: Mapped[int] = mapped_column(BigInteger)
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
