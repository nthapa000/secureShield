"""What other modules may use from proposal (Phase 0 stub, owner: Track B)."""

from dataclasses import dataclass, field
from uuid import UUID

from sqlalchemy.orm import Session

from app.pricing.public import MemberAge


@dataclass
class UnderwritingNote:
    """A plain-language underwriting hint shown with advisor results."""

    status: str
    message: str


@dataclass
class ProposalMember:
    """One member on an accepted proposal."""

    relation: str
    full_name: str
    dob: str


@dataclass
class Nominee:
    """The single nominee of a proposal."""

    name: str
    relationship: str
    share_pct: int


@dataclass
class AcceptedProposal:
    """An accepted proposal, locked for payment."""

    proposal_id: UUID
    customer_id: UUID
    quote_ref: str
    plan_id: str
    cover: int
    total: int
    members: list[ProposalMember] = field(default_factory=list)
    nominee: Nominee | None = None
    renewal_of_policy_no: str | None = None


# Stub: no notes until task B1.
def screen_need(
    members: list[MemberAge], cover: int, mentions_serious_condition: bool
) -> list[UnderwritingNote]:
    """Return underwriting hints for the advisor (pure)."""
    return []


# Stub: the brief's accepted Family Shield proposal (task B3 adds SELECT ... FOR UPDATE).
def get_accepted_proposal_for_update(
    session: Session, proposal_id: UUID, customer_id: UUID
) -> AcceptedProposal:
    """Return the accepted proposal for this customer."""
    return AcceptedProposal(
        proposal_id=proposal_id,
        customer_id=customer_id,
        quote_ref="BG-FS-10L-2026-0001",
        plan_id="BG-FS",
        cover=1000000,
        total=23296,
    )
