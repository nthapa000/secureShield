"""Shared metric functions for every eval adapter. Pure: no database, no network."""

from app.ai_gateway.rules import percentile  # noqa: F401  (re-exported for adapters)


# 1.0 when the two values are equal, else 0.0.
def exact(expected: object, actual: object) -> float:
    """Return 1.0 for an exact match."""
    return 1.0 if expected == actual else 0.0


# F1 of two sets (both empty counts as a perfect match).
def set_f1(expected: set, actual: set) -> float:
    """Return the harmonic mean of precision and recall."""
    if not expected and not actual:
        return 1.0
    overlap = len(expected & actual)
    if overlap == 0:
        return 0.0
    precision, recall = overlap / len(actual), overlap / len(expected)
    return 2 * precision * recall / (precision + recall)


# Share of the gold items found in the first k ranked results.
def recall_at_k(gold: set, ranked: list, k: int) -> float:
    """Return |gold in top k| / |gold|."""
    return len(gold & set(ranked[:k])) / len(gold) if gold else 1.0


# Reciprocal rank of the first gold item in the ranking (0 when absent).
def mrr(gold: set, ranked: list) -> float:
    """Return 1 / rank of the first gold hit."""
    for position, item in enumerate(ranked, start=1):
        if item in gold:
            return 1 / position
    return 0.0


# 1.0 when every needle appears in the text (case-insensitive).
def contains_all(text: str, needles: list[str]) -> float:
    """Return 1.0 if all needles are in text."""
    lowered = text.lower()
    return 1.0 if all(needle.lower() in lowered for needle in needles) else 0.0


# Share of true flags.
def rate(flags: list[bool]) -> float:
    """Return the fraction of True values (0.0 for an empty list)."""
    return sum(flags) / len(flags) if flags else 0.0
