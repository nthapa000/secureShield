"""Proposal routes (MAIN_PLAN 9.1, 9.2). Thin: auth and validation, then the service."""

from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.proposal import service
from app.proposal.schemas import ProposalOut, ProposalRequest, UnderwriterDecisionIn
from app.shared.auth import CurrentUser, require_roles
from app.shared.db import get_session

router = APIRouter()


# POST /api/proposals: create a proposal and run underwriting.
@router.post("/proposals", status_code=201, response_model=ProposalOut)
def submit_proposal(
    body: ProposalRequest,
    user: CurrentUser = Depends(require_roles("CUSTOMER")),
    session: Session = Depends(get_session, scope="function"),
) -> ProposalOut:
    """Return the stored proposal with its underwriting result."""
    return service.submit(session, user, body)


# GET /api/proposals/{id}: owner only.
@router.get("/proposals/{proposal_id}", response_model=ProposalOut)
def get_proposal(
    proposal_id: UUID,
    user: CurrentUser = Depends(require_roles("CUSTOMER")),
    session: Session = Depends(get_session, scope="function"),
) -> ProposalOut:
    """Return the caller's proposal."""
    return service.get_own(session, user, proposal_id)


# COULD: GET /api/staff/proposals (underwriters).
@router.get("/staff/proposals")
def referred_proposals(
    _user: CurrentUser = Depends(require_roles("UNDERWRITER")),
    session: Session = Depends(get_session, scope="function"),
) -> dict:
    """Return the referred proposals."""
    items = [p.model_dump(by_alias=True, mode="json") for p in service.list_referred(session)]
    return {"items": items, "page": 1, "size": len(items), "total": len(items)}


# COULD: POST /api/proposals/{id}/underwriter-decision.
@router.post("/proposals/{proposal_id}/underwriter-decision")
def underwriter_decision(
    proposal_id: UUID,
    body: UnderwriterDecisionIn,
    user: CurrentUser = Depends(require_roles("UNDERWRITER")),
    session: Session = Depends(get_session, scope="function"),
) -> dict:
    """Accept or decline a referred proposal."""
    return service.decide(session, user, proposal_id, body.decision, body.note)
