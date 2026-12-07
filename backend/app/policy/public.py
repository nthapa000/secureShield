"""What other modules may use from policy (Phase 0 stub, owner: Track B).

Stub contexts follow MAIN_PLAN 18.3: Neha's Care Plus and Priya's Family Shield.
"""

from dataclasses import dataclass, field
from datetime import date
from uuid import UUID

from sqlalchemy.orm import Session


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


NEHA_ID = UUID("00000000-0000-4000-8000-000000000001")
PRIYA_ID = UUID("00000000-0000-4000-8000-000000000002")
STUB_CONTEXTS = [
    PolicyContext(
        UUID("00000000-0000-4000-8000-0000000000b1"),
        "POL-HF-25-001207",
        NEHA_ID,
        "OR-CP",
        1000000,
        date(2026, 1, 14),
        date(2027, 1, 13),
        date(2025, 1, 14),
        "2025.1",
        "ACTIVE",
        [PolicyMemberView("self", "Neha Kulkarni")],
    ),
    PolicyContext(
        UUID("00000000-0000-4000-8000-0000000000b2"),
        "POL-HF-25-001300",
        PRIYA_ID,
        "BG-FS",
        1000000,
        date(2026, 10, 22),
        date(2027, 10, 21),
        date(2025, 10, 22),
        "2025.2",
        "ACTIVE",
        [PolicyMemberView("self", "Priya Nair")],
    ),
]


# Stub: find one of the two demo policies.
def get_policy_context(session: Session, policy_no: str) -> PolicyContext | None:
    """Return the policy facts or None (no owner check; callers check)."""
    return next((ctx for ctx in STUB_CONTEXTS if ctx.policy_no == policy_no), None)


# Stub: the customer's demo policies.
def list_customer_policy_contexts(session: Session, customer_id: UUID) -> list[PolicyContext]:
    """Return every policy of the customer."""
    return [ctx for ctx in STUB_CONTEXTS if ctx.customer_id == customer_id]


# Pure: covered when the date is inside the term and the policy is not cancelled.
def is_in_force(ctx: PolicyContext, on: date) -> bool:
    """Return True if the policy covers the given date."""
    return ctx.start_date <= on <= ctx.end_date and ctx.status != "CANCELLED"
