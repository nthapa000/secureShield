"""Agent routes (COULD; Phase 0 stubs returning empty answers; owner: Track A)."""

from typing import Any

from fastapi import APIRouter, Body, Depends

from app.shared.auth import CurrentUser, require_roles

router = APIRouter()
APPROVERS = ("SENIOR_CLAIMS_MANAGER", "CLAIMS_OFFICER")


# Stub for GET /api/agents/actions.
@router.get("/agents/actions")
def list_actions(
    _user: CurrentUser = Depends(require_roles("SENIOR_CLAIMS_MANAGER", "ADMIN")),
) -> dict:
    """Return agent activity (empty for now)."""
    return {"items": [], "page": 1, "size": 20, "total": 0}


# Stub for POST /api/agents/actions/{id}/decision.
@router.post("/agents/actions/{action_id}/decision")
def decide_action(
    action_id: str,
    body: dict[str, Any] = Body(...),
    _user: CurrentUser = Depends(require_roles(*APPROVERS)),
) -> dict:
    """Pretend the decision was saved."""
    return {"id": action_id, "status": body.get("decision", "approved")}


# Stub for POST /api/agents/runs.
@router.post("/agents/runs", status_code=201)
def start_run(
    body: dict[str, Any] = Body(...),
    _user: CurrentUser = Depends(require_roles("ADMIN", *APPROVERS)),
) -> dict:
    """Pretend an agent run started."""
    return {"runId": "00000000-0000-4000-8000-0000000000d1", "status": "queued"}


# Stub for PUT /api/agents/switches/{agent}.
@router.put("/agents/switches/{agent}")
def set_agent_switch(
    agent: str,
    body: dict[str, Any] = Body(...),
    _admin: CurrentUser = Depends(require_roles("ADMIN")),
) -> dict:
    """Pretend the switch changed."""
    return {"agent": agent, "paused": body.get("paused", True)}
