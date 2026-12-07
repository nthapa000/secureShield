"""Knowledge rules (pure, no DB, no network): confidence, question routing, source building."""

import re

PREDICTION_RE = re.compile(
    r"will (my|the|this|it|our) .{0,40}\b(be )?(paid|approved|accepted|cleared|settled)\b|"
    r"will .{0,20}\bclaim\b.{0,30}\b(paid|approved)\b",
    re.IGNORECASE,
)
NO_ACCESS_ANSWER = "No approved information is available for this user for that question."
NOT_FOUND_ANSWER = (
    "The approved documents do not contain this, so I will not guess. Customer care can help you."
)
PREDICTION_PREFIX = (
    "I cannot predict whether a claim will be accepted: authorised claims staff decide each "
    "claim against the policy wording. "
)
CLARIFY_ANSWER = "You have more than one plan. Which plan do you mean?"


# True when the question asks whether a claim will be paid or approved (we never predict).
def asks_for_prediction(question: str) -> bool:
    """Detect 'Will my claim be paid?' style questions."""
    return PREDICTION_RE.search(question) is not None


# Below this cosine score nothing in the documents is close enough to answer from.
# bge-small scores for good and bad matches overlap (0.61 to 0.88 vs 0.66), so the
# unknown-term check below does most of the NOT_FOUND work and this is only a floor.
MIN_SCORE = 0.58


# Confidence is decided by code, never by the model: HIGH once the question passed both gates.
def confidence_for(score: float) -> str:
    """HIGH at or above the floor, else LOW."""
    return "HIGH" if score >= MIN_SCORE else "LOW"


# Sources are built from the chunks the model used, never typed by the model.
def build_sources(used: list, retrieved: list) -> list[dict]:
    """Return unique (document, section, version) rows for the used passages."""
    chosen = used or retrieved[:1]
    seen, sources = set(), []
    for passage in chosen:
        key = (passage.document, passage.section, passage.version)
        if key not in seen:
            seen.add(key)
            sources.append({"document": key[0], "section": key[1], "version": key[2]})
    return sources


WORD_RE = re.compile(r"[a-z]{5,}")
PREFIX_LENGTH = 6  # compare word beginnings so "hospitalisation" matches "hospital"
GENERIC_WORDS = {
    "about", "above", "after", "again", "before", "being", "cover", "covered", "covers",
    "could", "does", "doing", "every", "first", "going", "have", "later", "might", "other",
    "plan", "policy", "please", "should", "still", "their", "there", "these", "those",
    "using", "what", "when", "where", "which", "while", "whom", "will", "with", "would",
    "claim", "claims", "money", "mine", "make", "made", "much", "many", "need", "needs",
    "tell", "show", "know", "like", "just", "also", "ever", "even", "into", "over", "same",
}  # fmt: skip


# Beginning of a word, used to compare question words with document words.
def word_stem(word: str) -> str:
    """Return the first PREFIX_LENGTH letters."""
    return word[:PREFIX_LENGTH]


# Stems of every longer word in the approved documents (built once from the chunk texts).
def vocabulary_stems(texts: list[str]) -> set[str]:
    """Return the set of word stems that occur in the documents."""
    return {word_stem(word) for text in texts for word in WORD_RE.findall(text.lower())}


# Question words that never appear in any document: the documents cannot answer those.
def unknown_terms(question: str, stems: set[str]) -> list[str]:
    """Return the content words of the question that the documents never use."""
    words = [w for w in WORD_RE.findall(question.lower()) if w not in GENERIC_WORDS]
    return [word for word in words if word_stem(word) not in stems]


UNKNOWN_TERM_CEILING = 0.75  # a strong match is trusted even when a word is new to the documents


# NOT_FOUND when nothing is close, or when the question uses words the documents never use
# and the best match is only middling.
def not_found(best_score: float, unknown: list[str]) -> bool:
    """Decide NOT_FOUND from the best cosine score and the unknown question words."""
    return best_score < MIN_SCORE or (bool(unknown) and best_score < UNKNOWN_TERM_CEILING)
