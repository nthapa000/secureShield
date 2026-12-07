"""What other modules may use from policy (signatures frozen in Phase 0; owner: Track B).

Used by claims (Track C) and AI-B "my plan", and by agents (Track A).
"""

from dataclasses import dataclass, field
from datetime import date
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.policy import rules
from app.policy.models import Policy, PolicyMember
from app.shared import clock


@dataclass
class PolicyMemberView:
    """A member on a policy."""

    relation: str
    full_name: str


@dataclass
class PolicyContext:
    """The policy facts other modules need."""

    policy_id: UUID
    policy_no: str
    customer_id: UUID
    plan_id: str
    cover: int
    start_date: date
    end_date: date
    cover_since: date
    wording_version: str
    status: str
    members: list[PolicyMemberView] = field(default_factory=list)


# Policy row to the shared context, with today's display status.
def to_context(session: Session, policy: Policy) -> PolicyContext:
    """Build the PolicyContext for a policy row."""
    members = session.scalars(select(PolicyMember).where(PolicyMember.policy_id == policy.id))
    status = rules.policy_status(policy.state, policy.start_date, policy.end_date, clock.today())
    return PolicyContext(
        policy_id=policy.id,
        policy_no=policy.policy_no,
        customer_id=policy.customer_id,
        plan_id=policy.plan_id,
        cover=policy.sum_insured,
        start_date=policy.start_date,
        end_date=policy.end_date,
        cover_since=policy.cover_since,
        wording_version=policy.wording_version,
        status=status,
        members=[PolicyMemberView(m.relation, m.full_name) for m in members],
    )


# One policy by number (no owner check here: callers check customer_id).
def get_policy_context(session: Session, policy_no: str) -> PolicyContext | None:
    """Return the policy facts or None."""
    policy = session.scalar(select(Policy).where(Policy.policy_no == policy_no))
    return to_context(session, policy) if policy else None


# Every policy of a customer, newest first.
def list_customer_policy_contexts(session: Session, customer_id: UUID) -> list[PolicyContext]:
    """Return every policy of the customer."""
    rows = session.scalars(
        select(Policy).where(Policy.customer_id == customer_id).order_by(Policy.start_date.desc())
    )
    return [to_context(session, row) for row in rows]


# Pure: covered when the date is inside the term and the policy is not cancelled.
def is_in_force(ctx: PolicyContext, on: date) -> bool:
    """Return True if the policy covers the given date."""
    return ctx.start_date <= on <= ctx.end_date and ctx.status != "CANCELLED"
