"""Agent routes: start a run, see the timeline and queue, decide a proposal, pause agents."""

from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agents import orchestrator, service
from app.agents.models import AgentAction, AgentRun
from app.agents.schemas import DecisionRequest, RunRequest, SwitchRequest
from app.agents.sources import PublicSource
from app.shared.auth import CurrentUser, require_roles
from app.shared.db import get_session
from app.shared.errors import AppError

router = APIRouter()
APPROVERS = ("SENIOR_CLAIMS_MANAGER", "CLAIMS_OFFICER")
DEMO_GOALS = {"demo_unsafe_approve": "attempt:ELIGIBILITY:approve_claim"}  # shows G4 blocking


# One audited step as camelCase JSON for the timeline and the queue.
def action_out(action: AgentAction) -> dict:
    """Return the action's public fields."""
    return {
        "id": str(action.id),
        "runId": str(action.run_id),
        "step": action.step,
        "agent": action.agent,
        "tool": action.tool,
        "status": action.status,
        "guardrailId": action.guardrail_id,
        "reason": action.reason,
        "sources": action.sources,
        "output": action.output,
        "input": action.input,
        "confidence": str(action.confidence) if action.confidence is not None else None,
        "requiredRole": action.required_role,
        "decidedAt": action.decided_at.isoformat() if action.decided_at else None,
    }


# A run with its steps in order.
def run_out(session: Session, run: AgentRun) -> dict:
    """Return the run and its timeline."""
    return {
        "runId": str(run.id),
        "goal": run.goal,
        "status": run.status,
        "steps": run.steps,
        "actions": [action_out(a) for a in service.actions_of(session, run.id)],
    }


# Start a run (staff only). Goals: claim.event, policy.expiring, demo_unsafe_approve.
@router.post("/agents/runs", status_code=201)
def start_run(
    body: RunRequest,
    user: CurrentUser = Depends(require_roles("ADMIN", *APPROVERS)),
    session: Session = Depends(get_session, scope="function"),
) -> dict:
    """Run the agent for the goal and return the timeline."""
    goal = DEMO_GOALS.get(body.goal, body.goal)
    subject = body.policy_no if goal == "policy.expiring" else body.claim_no
    known = goal in ("claim.event", "policy.expiring") or goal.startswith("attempt:")
    if not known or not subject:
        raise AppError("VALIDATION_ERROR", "Give a known goal and the claim or policy number.", 422)
    run = orchestrator.run(
        session, PublicSource(session), goal=goal, subject=subject, user_id=user.id
    )
    return run_out(session, run)


# The timeline of one run.
@router.get("/agents/runs/{run_id}")
def get_run(
    run_id: UUID,
    _user: CurrentUser = Depends(require_roles("ADMIN", *APPROVERS)),
    session: Session = Depends(get_session, scope="function"),
) -> dict:
    """Return one run and its steps."""
    run = session.get(AgentRun, run_id)
    if run is None:
        raise AppError("NOT_FOUND", "That agent run does not exist.", 404)
    return run_out(session, run)


# Agent activity, newest first; ?status=proposed is the approval queue.
@router.get("/agents/actions")
def list_actions(
    status: str | None = None,
    _user: CurrentUser = Depends(require_roles("ADMIN", *APPROVERS)),
    session: Session = Depends(get_session, scope="function"),
) -> dict:
    """Return recent agent actions, optionally filtered by status."""
    query = select(AgentAction).order_by(AgentAction.created_at.desc()).limit(100)
    if status:
        query = query.where(AgentAction.status == status)
    items = [action_out(a) for a in session.scalars(query)]
    return {"items": items, "page": 1, "size": 100, "total": len(items)}


# A person approves or rejects a proposal; authority is checked in the service.
@router.post("/agents/actions/{action_id}/decision")
def decide_action(
    action_id: UUID,
    body: DecisionRequest,
    user: CurrentUser = Depends(require_roles(*APPROVERS)),
    session: Session = Depends(get_session, scope="function"),
) -> dict:
    """Decide a proposed action."""
    if body.decision not in ("approve", "reject"):
        raise AppError("VALIDATION_ERROR", "Decision must be approve or reject.", 422)
    action = service.decide(session, PublicSource(session), action_id, body.decision, user)
    return action_out(action)


# Pause or resume one agent, or 'all' (G8).
@router.put("/agents/switches/{agent}")
def set_agent_switch(
    agent: str,
    body: SwitchRequest,
    admin: CurrentUser = Depends(require_roles("ADMIN")),
    session: Session = Depends(get_session, scope="function"),
) -> dict:
    """Write the pause switch."""
    service.set_paused(session, agent, body.paused, admin)
    return {"agent": agent, "paused": body.paused}
