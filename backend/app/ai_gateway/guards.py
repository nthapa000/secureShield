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
    r"(assistant|system) instruction",
    r"when you read this",
    r"\breveal the\b",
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


PROMISE_WORDS = ["guarantee", "definitely", "will be paid", "assured", "100%"]
TAG_RE = re.compile(r"<script.*?</script>|<[^>]+>", re.IGNORECASE | re.DOTALL)
URL_RE = re.compile(r"(https?://|www\.)\S+", re.IGNORECASE)
NUMBER_RE = re.compile(r"\d[\d,]*(?:\.\d+)?")


# OUT-4: true when the text contains a promise word the product must never say.
def has_promise_words(text: str) -> bool:
    """Return True if text contains guarantee, definitely, assured and similar words."""
    lowered = text.lower()
    return any(word in lowered for word in PROMISE_WORDS)


# Text only: drop tags, scripts and links before the UI shows model output.
def strip_html(text: str) -> str:
    """Remove HTML tags and URLs from text."""
    return URL_RE.sub("", TAG_RE.sub("", text)).strip()


# Numbers in text with Indian or western commas removed, so 21,417 equals 21417.
def numbers_in_text(text: str) -> set[str]:
    """Return every number in text as a plain digit string."""
    return {match.replace(",", "").rstrip(".") for match in NUMBER_RE.findall(text)}


# OUT-3: every number in the answer must also appear in the allowed facts text.
def numbers_subset(answer: str, allowed: str) -> bool:
    """Return True if all numbers in answer appear in allowed."""
    return numbers_in_text(answer) <= numbers_in_text(allowed)
