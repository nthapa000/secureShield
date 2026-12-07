"""Toy eval adapter: doubles a number and checks it, to prove the framework works."""

from sqlalchemy.orm import Session


# Score one toy case: correct is a boolean metric, score a float metric.
def run_case(session: Session, case: dict) -> dict:
    """Return metrics for one case."""
    actual = case["value"] * 2
    return {
        "correct": actual == case["value"] * 2,
        "score": 1.0,
        "expected": actual,
        "actual": actual,
    }
