"""What other modules may use from knowledge: wording version in force and passage search."""

from dataclasses import dataclass
from datetime import date
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.knowledge.models import KnowledgeDocument
from app.knowledge.retrieve import POLICY_WORDING, search_passages
from app.pricing.public import get_plan
from app.shared import clock

STAFF_AUDIENCES = ["CUSTOMER", "STAFF"]


@dataclass
class Passage:
    """One retrieved passage with its source and score."""

    chunk_id: UUID
    document: str
    section: str
    version: str
    text: str
    score: float


# The plan's name as written in the documents (None when the plan id is unknown).
def plan_name_of(session: Session, plan_id: str | None) -> str | None:
    """Look the plan name up through pricing's public interface."""
    plan = get_plan(session, plan_id) if plan_id else None
    return plan.plan_name if plan else None


# The wording version that applies to a plan on a date, read from the indexed documents.
def wording_version_in_force(session: Session, plan_id: str, on: date) -> str:
    """Return the wording version in force on a date; falls back to 2025.1 when none."""
    name = plan_name_of(session, plan_id)
    rows = session.scalars(
        select(KnowledgeDocument).where(
            KnowledgeDocument.doc_type == POLICY_WORDING,
            KnowledgeDocument.plan == name,
            KnowledgeDocument.effective_date <= on,
            KnowledgeDocument.state == "INDEXED",
        )
    ).all()
    in_force = [d for d in rows if d.superseded_on is None or d.superseded_on >= on]
    return max(in_force, key=lambda d: d.effective_date).version if in_force else "2025.1"


# Ranked passages for a question; the audience decides which documents may be read.
def search(
    session: Session, question: str, *, audience: str, plan_id: str | None, as_of: date
) -> list[Passage]:
    """Return up to 4 passages (used by the agents and by the assistant)."""
    audiences = STAFF_AUDIENCES if audience == "STAFF" else ["CUSTOMER"]
    found = search_passages(
        session,
        question,
        audiences=audiences,
        plan_name=plan_name_of(session, plan_id),
        wording_date=as_of,
        today=clock.today(),
    )
    return [Passage(f.chunk_id, f.document, f.section, f.version, f.text, f.score) for f in found]
