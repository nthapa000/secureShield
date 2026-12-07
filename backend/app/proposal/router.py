"""Proposal routes (Phase 0 stubs in MAIN_PLAN 9.2 shapes; owner: Track B)."""

from typing import Any

from fastapi import APIRouter, Body, Depends

from app.shared.auth import CurrentUser, require_roles

router = APIRouter()

STUB_PROPOSAL = {
    "proposalId": "00000000-0000-4000-8000-0000000000a1",
    "status": "ACCEPTED",
    "reasons": [
        {
            "rule": "OTHER_CONDITION",
            "member": "Aditya Kulkarni",
            "message": (
                "Hypertension accepted with the plan's standard waiting period, no extra premium."
            ),
        }
    ],
    "checks": [
        {
            "rule": "ADULT_ENTRY_AGE",
            "passed": True,
            "message": "Eldest adult 35 is within 18 to 65.",
        }
    ],
    "canPay": True,
    "totalPayable": 23296,
}


# Stub for POST /api/proposals.
@router.post("/proposals", status_code=201)
def submit_proposal(
    body: dict[str, Any] = Body(...), _user: CurrentUser = Depends(require_roles("CUSTOMER"))
) -> dict:
    """Return an accepted proposal."""
    return STUB_PROPOSAL


# Stub for GET /api/proposals/{id}.
@router.get("/proposals/{proposal_id}")
def get_proposal(proposal_id: str, _user: CurrentUser = Depends(require_roles("CUSTOMER"))) -> dict:
    """Return the accepted proposal."""
    return {**STUB_PROPOSAL, "proposalId": proposal_id}


# COULD stub for GET /api/staff/proposals.
@router.get("/staff/proposals")
def referred_proposals(_user: CurrentUser = Depends(require_roles("UNDERWRITER"))) -> dict:
    """Return the referred proposals (empty for now)."""
    return {"items": [], "page": 1, "size": 20, "total": 0}


# COULD stub for POST /api/proposals/{id}/underwriter-decision.
@router.post("/proposals/{proposal_id}/underwriter-decision")
def underwriter_decision(
    proposal_id: str,
    body: dict[str, Any] = Body(...),
    _user: CurrentUser = Depends(require_roles("UNDERWRITER")),
) -> dict:
    """Pretend the decision was saved."""
    return {"proposalId": proposal_id, "status": body.get("decision", "ACCEPTED")}
