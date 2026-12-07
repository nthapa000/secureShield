"""Tables owned by the proposal module (MAIN_PLAN 10.3); no other module touches them."""

import uuid
from datetime import date, datetime

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Text,
    Uuid,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.shared.db import Base


class Proposal(Base):
    """A proposal for a saved quote, with the underwriting result."""

    __tablename__ = "proposals"
    __table_args__ = (
        CheckConstraint("status IN ('ACCEPTED','REFERRED','DECLINED')", name="proposals_status"),
        CheckConstraint("nominee_share_pct = 100", name="proposals_nominee_share"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    quote_ref: Mapped[str] = mapped_column(Text)
    customer_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    status: Mapped[str] = mapped_column(Text)
    reasons: Mapped[list] = mapped_column(JSONB)
    checks: Mapped[list] = mapped_column(JSONB)
    rules_version: Mapped[str] = mapped_column(Text)
    plan_id: Mapped[str] = mapped_column(Text)
    sum_insured: Mapped[int] = mapped_column(BigInteger)
    total_inr: Mapped[int] = mapped_column(BigInteger)
    nominee_name: Mapped[str] = mapped_column(Text)
    nominee_relationship: Mapped[str] = mapped_column(Text)
    nominee_share_pct: Mapped[int] = mapped_column(Integer)
    address: Mapped[dict] = mapped_column(JSONB)
    info_true_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    wording_read_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    renewal_of_policy_no: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class ProposalMember(Base):
    """One person on a proposal, with their declared condition and rule result."""

    __tablename__ = "proposal_members"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    proposal_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("proposals.id"), index=True)
    relation: Mapped[str] = mapped_column(Text)
    full_name: Mapped[str] = mapped_column(Text)
    dob: Mapped[date] = mapped_column(Date)
    condition_code: Mapped[str | None] = mapped_column(Text, nullable=True)
    condition_details: Mapped[str | None] = mapped_column(Text, nullable=True)
    condition_since_year: Mapped[int | None] = mapped_column(Integer, nullable=True)
    result: Mapped[str] = mapped_column(Text)
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
