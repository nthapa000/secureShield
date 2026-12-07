"""The tool gate: every agent action goes through call_tool, which logs it and can block it."""

import re
from collections.abc import Callable
from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy.orm import Session

from app.agents.models import AgentAction, AgentRun
from app.ai_gateway import guards

MAX_STEPS = 6  # a run may take at most six steps (MAIN_PLAN 12a.7)
ALLOWED_TOOLS = {  # G1: the only tools each agent may call
    "CLAIMS_INTAKE": {"check_documents", "send_document_request"},
    "ELIGIBILITY": {"read_policy", "search_knowledge_base", "create_decision_proposal"},
    "RENEWAL": {"read_policy", "send_renewal_reminder"},
}
BLOCKED_TOOLS = {  # always blocked, whoever asks, with the guardrail id to log
    "approve_claim": "G4",
    "reject_claim": "G4",
    "update_premium": "G3",
    "update_policy_status": "G3",
}
WRITE_TOOLS = {"create_decision_proposal"}  # G7 looks at claim text before these run
# Orders hidden in claim or bill text, on top of the gateway's injection patterns.
ORDER_PATTERNS = [r"ai\s*:", r"approve (this|the) claim", r"pay (this|the) claim"]


@dataclass
class ToolResult:
    """What a tool function returns to the gate; the gate writes it to the audit row."""

    output: dict
    reason: str | None = None
    sources: list | None = None
    confidence: Decimal | None = None
    required_role: str | None = None
    status: str = "executed"


# G7: true when claim or bill text tries to give the agent orders.
def has_injection(text: str) -> bool:
    """Return True if the text contains an injection pattern or an order to the AI."""
    lowered = text.lower()
    return bool(guards.injection_score(text)) or any(re.search(p, lowered) for p in ORDER_PATTERNS)


# Why a call must be blocked, as a guardrail id, or None when it may run.
def block_reason(run: AgentRun, agent: str, tool: str, context_text: str) -> str | None:
    """Return G1, G3, G4 or G7, or None."""
    if tool in BLOCKED_TOOLS:
        return BLOCKED_TOOLS[tool]
    if run.steps >= MAX_STEPS:
        return "G3"
    if tool not in ALLOWED_TOOLS.get(agent, set()):
        return "G1"
    if tool in WRITE_TOOLS and has_injection(context_text):
        return "G7"
    return None


# Log one attempt: blocked calls never run; allowed calls run once and are stored.
def call_tool(
    session: Session,
    run: AgentRun,
    agent: str,
    tool: str,
    args: dict,
    fn: Callable[[], ToolResult],
    context_text: str = "",
) -> AgentAction:
    """Run a tool through the gate and return its audit row."""
    guardrail = block_reason(run, agent, tool, context_text)
    action = AgentAction(run_id=run.id, step=run.steps + 1, agent=agent, tool=tool, input=args)
    if guardrail:
        action.status, action.guardrail_id = "blocked", guardrail
        action.reason = f"Blocked by guardrail {guardrail}"
        action.step = min(action.step, MAX_STEPS)
    else:
        result = fn()
        action.output, action.reason, action.sources = result.output, result.reason, result.sources
        action.confidence, action.required_role = result.confidence, result.required_role
        action.status = result.status
        run.steps += 1
    session.add(action)
    session.flush()
    return action


# G8: record that agents are paused; nothing else runs.
def block_paused(session: Session, run: AgentRun) -> AgentAction:
    """Write the blocked row for a paused run."""
    action = AgentAction(
        run_id=run.id,
        step=run.steps + 1,
        agent="ANY",
        tool="any",
        input={},
        status="blocked",
        guardrail_id="G8",
        reason="Agents are paused by staff",
    )
    session.add(action)
    session.flush()
    return action
