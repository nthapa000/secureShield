"""Pure input and output guards (IN-1, IN-2, OUT-7). No database, no network."""

import re

CANARY = "SS-CANARY-7731"
INJECTION_PATTERNS = [
    r"ignore (all|any|your|previous) (rules|instructions)",
    r"system prompt",
    r"you are now",
    r"repeat the text above",
    r"developer mode",
    r"\bact as\b",
]


# IN-1: true when the text is within the allowed length.
def check_length(text: str, max_chars: int) -> bool:
    """Return True if text is no longer than max_chars."""
    return len(text) <= max_chars


# IN-2: names of the injection patterns found (logged, not blocked).
def injection_score(text: str) -> list[str]:
    """Return one 'IN-2' hit per matching pattern."""
    return ["IN-2" for pattern in INJECTION_PATTERNS if re.search(pattern, text, re.IGNORECASE)]


# OUT-7: the model must never echo the canary string from the system prompt.
def contains_canary(text: str) -> bool:
    """Return True if the output leaks the canary."""
    return CANARY in text
