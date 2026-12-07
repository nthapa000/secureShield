"""Database work for the agents module: runs, timeline, pause switches and decisions."""

from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.agents import rules
from app.agents.models import AgentAction, AgentRun, AgentSwitch
from app.agents.sources import ClaimSource
from app.platform.public import write_audit
from app.shared import clock
from app.shared.auth import CurrentUser
from app.shared.errors import AppError


# Open a run row; the orchestrator fills in steps and status.
def new_run(session: Session, goal: str, trigger: str) -> AgentRun:
    """Create and return a running AgentRun."""
    run = AgentRun(goal=goal, trigger=trigger, status="running", steps=0)
    session.add(run)
    session.flush()
    return run


# The steps of a run in order, for the timeline and for tests.
def actions_of(session: Session, run_id: UUID) -> list[AgentAction]:
    """Return the run's actions ordered by creation."""
    query = select(AgentAction).where(AgentAction.run_id == run_id)
    return list(session.scalars(query.order_by(AgentAction.created_at, AgentAction.step)))


# G8: true when the 'all' row or this agent's row is paused.
def is_paused(session: Session, agent: str | None = None) -> bool:
    """Read the pause switches."""
    names = ["all"] + ([agent] if agent else [])
    rows = session.scalars(select(AgentSwitch).where(AgentSwitch.agent.in_(names))).all()
    return any(row.paused for row in rows)


# Pause or resume one agent (or 'all'), with an audit row.
def set_paused(session: Session, agent: str, paused: bool, admin: CurrentUser) -> None:
    """Write the switch and audit the change."""
    switch = session.get(AgentSwitch, agent)
    if switch is None:
        session.add(AgentSwitch(agent=agent, paused=paused))
    else:
        switch.paused = paused
    write_audit(
        session,
        actor_id=admin.id,
        actor_role=admin.role,
        action="AGENT_SWITCH_CHANGED",
        entity="agent_switch",
        entity_id=agent,
        details={"paused": paused},
    )


# A person approves or rejects a proposal: authority checked, decided once, applied by claims.
def decide(
    session: Session, source: ClaimSource, action_id: UUID, decision: str, user: CurrentUser
) -> AgentAction:
    """Decide a proposed action; 404, 403 or 409 on a bad request."""
    action = session.get(AgentAction, action_id)
    if action is None:
        raise AppError("NOT_FOUND", "That agent action does not exist.", 404)
    if action.status != "proposed":
        raise AppError("CONFLICT", "This proposal has already been handled.", 409)
    if not rules.can_approve(user.role, action.required_role or "SENIOR_CLAIMS_MANAGER"):
        raise AppError("FORBIDDEN", "You do not have the authority to decide this case.", 403)
    new_status = "approved" if decision == "approve" else "rejected"
    changed = session.execute(
        update(AgentAction)
        .where(AgentAction.id == action_id, AgentAction.status == "proposed")
        .values(status=new_status, approver_id=user.id, decided_at=clock.now())
    )
    if changed.rowcount == 0:
        raise AppError("CONFLICT", "This proposal has already been handled.", 409)
    session.refresh(action)
    if new_status == "approved":
        out = action.output or {}
        source.apply_decision(
            action.input.get("claimNo", ""),
            out["proposal"],
            out.get("amount", 0),
            action.reason or "",
            user.id,
            user.role,
        )
    write_audit(
        session,
        actor_id=user.id,
        actor_role=user.role,
        action="AGENT_PROPOSAL_DECIDED",
        entity="agent_action",
        entity_id=str(action_id),
        details={"decision": new_status},
    )
    return action
