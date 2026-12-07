"""The orchestrator: plain code picks the agent for a goal and runs it within six steps and 60 s."""

import time
from uuid import UUID

from sqlalchemy.orm import Session

from app.agents import flows, gate, service
from app.agents.models import AgentRun
from app.agents.sources import ClaimSource
from app.shared import clock

MAX_SECONDS = 60  # a run stops taking steps after this long (MAIN_PLAN 12a.7)
SYSTEM_USER_ID = UUID("00000000-0000-4000-8000-0000000000a0")  # scheduled runs and demos


# Run one goal: "claim.event" (claim number), "policy.expiring" (policy number) or
# "attempt:<AGENT>:<tool>" (the demo of a blocked tool). Returns the finished run row.
def run(
    session: Session,
    source: ClaimSource,
    *,
    goal: str,
    subject: str,
    user_id: UUID = SYSTEM_USER_ID,
) -> AgentRun:
    """Run the matching agent and close the run."""
    started = time.monotonic()
    agent_run = service.new_run(session, goal, trigger=subject)
    if service.is_paused(session):
        gate.block_paused(session, agent_run)  # G8: nothing else runs
        return finish(agent_run, "blocked")
    if goal.startswith("attempt:"):
        _, agent, tool = goal.split(":", 2)
        gate.call_tool(session, agent_run, agent, tool, {"claimNo": subject}, no_tool)
    elif time.monotonic() - started > MAX_SECONDS:
        return finish(agent_run, "timeout")
    elif goal == "claim.event":
        claim_flow(session, agent_run, source, subject, user_id)
    elif goal == "policy.expiring":
        agent_run.agent = "RENEWAL"
        flows.renewal(session, agent_run, source, subject)
    return finish(agent_run, "done")


# The tool function for an attempted blocked tool: allowed tools in an attempt do nothing.
def no_tool() -> gate.ToolResult:
    """Return an empty result (only reached if a tool were allowed, which the demo never uses)."""
    return gate.ToolResult(output={})


# Claim event: intake first; eligibility only when the documents are complete.
def claim_flow(session, agent_run, source, claim_no, user_id) -> None:
    """Run intake, then eligibility."""
    claim = source.claim(claim_no)
    if claim is None:
        return
    agent_run.agent = "CLAIMS_INTAKE"
    if flows.intake(session, agent_run, source, claim):
        agent_run.agent = "ELIGIBILITY"
        flows.eligibility(session, agent_run, source, claim, user_id)


# Close the run row with a status and the end time.
def finish(agent_run: AgentRun, status: str) -> AgentRun:
    """Set the final status and time."""
    agent_run.status = status
    agent_run.ended_at = clock.now()
    return agent_run
