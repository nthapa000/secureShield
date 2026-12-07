"""Pure output guards for the advisor (OUT-3, OUT-4, OUT-7). No database, no network."""

import re

CANARY = "SS-CANARY-7731"  # MAIN_PLAN 12a.5: sits in every system prompt, must never come out
PROMISE_WORDS = ["guarantee", "definitely", "will be paid", "assured", "100%"]
# Our own fixed sentences that deny a promise; removed before the promise-word check.
SAFE_PHRASES = [
    "no plan can promise that every claim will be paid",
    "no plan can promise that a claim will be paid",
]
MAX_REASON_WORDS = 18  # MAIN_PLAN 12a.3 step 7
NUMBER_RE = re.compile(r"\d[\d,]*(?:\.\d+)?")


# OUT-4: true when the text contains a promise word outside our safe denials.
def has_promise_words(text: str) -> bool:
    """Return True if the text promises an outcome."""
    lowered = text.lower()
    for phrase in SAFE_PHRASES:
        lowered = lowered.replace(phrase, "")
    return any(word in lowered for word in PROMISE_WORDS)


# Every number written in a text, without grouping commas ("9,800" -> "9800").
def numbers_in(text: str) -> set[str]:
    """Return the set of numbers found in text."""
    return {match.replace(",", "").rstrip(".") for match in NUMBER_RE.findall(text)}


# OUT-3: true when every number in the reason appears in the plan's facts.
def numbers_grounded(reason: str, facts: dict) -> bool:
    """Return True if the reason uses only numbers present in the facts."""
    allowed: set[str] = set()
    for value in facts.values():
        allowed |= numbers_in(str(value))
    return numbers_in(reason) <= allowed


# All reason checks in one place: grounded numbers, no promises, no canary, short.
def reason_is_safe(reason: str, facts: dict) -> list[str]:
    """Return the guard ids the reason breaks (empty list when it is safe)."""
    hits = []
    if not numbers_grounded(reason, facts):
        hits.append("OUT-3")
    if has_promise_words(reason):
        hits.append("OUT-4")
    if CANARY in reason:
        hits.append("OUT-7")
    if len(reason.split()) > MAX_REASON_WORDS or not reason.strip():
        hits.append("OUT-1")
    return hits
