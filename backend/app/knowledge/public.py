"""What other modules may use from knowledge (Phase 0 stub, owner: Track C)."""

from dataclasses import dataclass
from datetime import date
from uuid import UUID, uuid4

from sqlalchemy.orm import Session

# Wording version rule from MAIN_PLAN 18.3; the real lookup arrives in task C1.
FS_WORDING_CHANGE_DATE = date(2026, 4, 1)


@dataclass
class Passage:
    """One retrieved passage with its source and score."""

    chunk_id: UUID
    document: str
    section: str
    version: str
    text: str
    score: float


# Stub: Family Shield changed wording on 2026-04-01; the other plans stay on 2025.1.
def wording_version_in_force(session: Session, plan_id: str, on: date) -> str:
    """Return the wording version that applies to a plan on a date."""
    if plan_id == "BG-FS":
        return "2025.2" if on < FS_WORDING_CHANGE_DATE else "2026.1"
    return "2025.1"


# Stub: one passage so agents and tests have something to read.
def search(
    session: Session, question: str, *, audience: str, plan_id: str | None, as_of: date
) -> list[Passage]:
    """Return ranked passages for a question."""
    return [
        Passage(
            uuid4(),
            "Family Shield Policy Wording",
            "Waiting periods",
            "2026.1",
            "Declared conditions are covered after 24 months of continuous cover.",
            0.91,
        )
    ]
