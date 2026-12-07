"""What other modules may use from proposal (signatures frozen in Phase 0; owner: Track B)."""

from dataclasses import dataclass, field
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.pricing.public import MemberAge
from app.proposal import rules
from app.proposal.models import Proposal
from app.proposal.models import ProposalMember as ProposalMemberRow
from app.proposal.rules import UnderwritingNote
from app.shared.errors import AppError

__all__ = [
    "AcceptedProposal",
    "Nominee",
    "ProposalMember",
    "UnderwritingNote",
    "get_accepted_proposal_for_update",
    "screen_need",
]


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


# Underwriting hints for the advisor: entry ages, high cover, serious condition (no diagnosis).
def screen_need(
    members: list[MemberAge], cover: int, mentions_serious_condition: bool
) -> list[UnderwritingNote]:
    """Return underwriting hints for the advisor (pure)."""
    pairs = [(member.relation, member.age) for member in members]
    return rules.screen_need(pairs, cover, mentions_serious_condition)


# Lock the customer's proposal row until the caller's transaction ends (serializes double
# clicks, MAIN_PLAN 12.3). Someone else's proposal is 404; a non-accepted one is 409.
def get_accepted_proposal_for_update(
    session: Session, proposal_id: UUID, customer_id: UUID
) -> AcceptedProposal:
    """Return the accepted proposal for this customer, locked FOR UPDATE."""
    proposal = session.scalar(
        select(Proposal)
        .where(Proposal.id == proposal_id, Proposal.customer_id == customer_id)
        .with_for_update()
    )
    if proposal is None:
        raise AppError("NOT_FOUND", "That proposal was not found.", 404)
    if proposal.status != "ACCEPTED":
        raise AppError("PROPOSAL_NOT_ACCEPTED", "Only an accepted proposal can be paid for.", 409)
    rows = session.scalars(
        select(ProposalMemberRow).where(ProposalMemberRow.proposal_id == proposal.id)
    )
    return AcceptedProposal(
        proposal_id=proposal.id,
        customer_id=proposal.customer_id,
        quote_ref=proposal.quote_ref,
        plan_id=proposal.plan_id,
        cover=proposal.sum_insured,
        total=proposal.total_inr,
        members=[ProposalMember(r.relation, r.full_name, r.dob.isoformat()) for r in rows],
        nominee=Nominee(
            proposal.nominee_name, proposal.nominee_relationship, proposal.nominee_share_pct
        ),
        renewal_of_policy_no=proposal.renewal_of_policy_no,
    )
