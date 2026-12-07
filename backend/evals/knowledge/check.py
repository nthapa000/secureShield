"""Eval check for knowledge: run_case is filled in by the feature owner."""

from sqlalchemy.orm import Session


# Phase 0: no cases yet, so nothing to score.
def run_case(session: Session, case: dict) -> dict[str, bool | float]:
    """Score one eval case."""
    return {}
