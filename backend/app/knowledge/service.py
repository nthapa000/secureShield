"""Knowledge pipeline: guard, filtered retrieval, threshold, model answer, code-built sources."""

from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai_gateway.guards import has_promise_words, strip_html
from app.ai_gateway.public import AiTrace, AiUnavailable, complete
from app.knowledge import rules
from app.knowledge.models import KnowledgeChunk, KnowledgeDocument
from app.knowledge.public import Passage, search
from app.knowledge.schemas import GroundedAnswer
from app.shared import clock

DISCLAIMER = (
    "Answers come only from approved SecureShield documents. A claims officer decides every claim."
)
STAFF_MARGIN = 0.03  # staff document must beat the best customer one by this much
PREDICTION_QUERY = "Who decides a claim and can the assistant approve or reject it"


# The empty reply every mode starts from.
def base_reply(mode: str, followup: bool, next_step: str | None) -> dict:
    """Return the response skeleton (MAIN_PLAN 12a.4)."""
    return {
        "mode": mode,
        "answer": None,
        "confidence": "LOW",
        "sources": [],
        "followUpRequired": followup,
        "nextStep": next_step,
        "disclaimer": DISCLAIMER,
    }


# The date that picks the wording version: the policy start date, or today for a new purchase.
def wording_date(policy_start: str | None) -> date:
    """Return the policy start date when given, else today (DEMO_TODAY)."""
    return date.fromisoformat(policy_start) if policy_start else clock.today()


# Format passages as untrusted data for the prompt: ids c1..c4 inside <doc> tags.
def format_chunks(passages: list[Passage]) -> str:
    """Return the <doc> blocks the answer prompt expects."""
    return "\n".join(
        f'<doc id="c{i}" title="{p.document}" section="{p.section}">{p.text}</doc>'
        for i, p in enumerate(passages, start=1)
    )


# Ask the model; returns the grounded answer or None when the model cannot be used.
def model_answer(trace: AiTrace, question: str, passages: list[Passage]) -> GroundedAnswer | None:
    """Call the gateway once; AiUnavailable means the caller uses the fallback."""
    variables = {"question": question, "chunks": format_chunks(passages)}
    return complete(trace, "knowledge/answer", variables, GroundedAnswer, "mid")


# Everything after the gateway's input guards: returns the reply and the passages used.
def answer_question(
    session: Session,
    trace: AiTrace,
    question: str,
    *,
    role: str,
    plan_id: str | None,
    policy_start: str | None,
    holds_several_plans: bool = False,
) -> dict:
    """Build the reply for a question; the model never sets confidence or sources."""
    if holds_several_plans and plan_id is None:
        reply = base_reply("CLARIFY", True, None)
        reply["answer"], reply["confidence"] = rules.CLARIFY_ANSWER, "MEDIUM"
        return reply
    predicting = rules.asks_for_prediction(question)
    query = PREDICTION_QUERY if predicting else question
    audience = "STAFF" if role == "STAFF" else "CUSTOMER"
    start = wording_date(policy_start)
    passages = search(session, query, audience=audience, plan_id=plan_id, as_of=start)
    best = max((p.score for p in passages), default=0.0)
    if audience == "CUSTOMER" and staff_document_wins(session, query, plan_id, start, best):
        trace.guard_hits.append("RAG-STAFF")
        reply = base_reply("NO_ACCESS", True, "CUSTOMER_CARE")
        reply["answer"] = rules.NO_ACCESS_ANSWER
        return reply
    if rules.not_found(best, unknown_terms_in(session, question)):
        trace.guard_hits.append("RAG-LOW")  # no model call: the documents do not hold the answer
        reply = base_reply("NOT_FOUND", True, "CUSTOMER_CARE")
        reply["answer"] = rules.NOT_FOUND_ANSWER
        return reply
    try:
        result = model_answer(trace, trace.input_masked, passages)
    except AiUnavailable:
        return fallback_reply(passages)
    return grounded_reply(result, passages, best, predicting, plan_id, start)


# True when the best match over all documents is a staff-only one clearly better than ours.
def staff_document_wins(
    session: Session, query: str, plan_id: str | None, start: date, customer_best: float
) -> bool:
    """A customer asking something only staff documents answer gets NO_ACCESS."""
    everything = search(session, query, audience="STAFF", plan_id=plan_id, as_of=start)
    if not everything:
        return False
    top = everything[0]
    return (
        top.score >= rules.MIN_SCORE
        and top.score > customer_best + STAFF_MARGIN
        and is_staff_only(session, top)
    )


_stems: set[str] = set()


# Question words the documents never use (the vocabulary is read once per process).
def unknown_terms_in(session: Session, question: str) -> list[str]:
    """Return unknown content words of the question."""
    if not _stems:
        _stems.update(rules.vocabulary_stems(list(session.scalars(select(KnowledgeChunk.text)))))
    return rules.unknown_terms(question, _stems)


# True when the passage comes from a document the customer may not read.
def is_staff_only(session: Session, passage: Passage) -> bool:
    """Look the chunk's document audience up."""
    row = session.get(KnowledgeChunk, passage.chunk_id)
    document = session.get(KnowledgeDocument, row.document_id) if row else None
    return document is not None and document.audience == "STAFF"


# Model is down or invalid: show the top passages and offer customer care.
def fallback_reply(passages: list[Passage]) -> dict:
    """Return FALLBACK with the passages as plain text."""
    reply = base_reply("FALLBACK", True, "CUSTOMER_CARE")
    reply["passages"] = [
        {"document": p.document, "section": p.section, "version": p.version, "text": p.text}
        for p in passages[:2]
    ]
    return reply


# A good answer: strip HTML, refuse promise words, sources and confidence from code.
def grounded_reply(
    result: GroundedAnswer,
    passages: list[Passage],
    best: float,
    predicting: bool,
    plan_id: str | None,
    start: date,
) -> dict:
    """Shape the ANSWER reply, or NOT_FOUND when the model says it cannot answer."""
    if not result.answerable:
        reply = base_reply("NOT_FOUND", True, "CUSTOMER_CARE")
        reply["answer"] = rules.NOT_FOUND_ANSWER
        return reply
    by_id = {f"c{i}": p for i, p in enumerate(passages, start=1)}
    used = [by_id[i] for i in result.used_ids if i in by_id]
    text = strip_html(result.answer)
    if has_promise_words(text):
        text = "The documents describe the rules, but no outcome can be promised."
    confidence = rules.confidence_for(best)
    reply = base_reply(
        "ANSWER", confidence != "HIGH", None if confidence == "HIGH" else "CUSTOMER_CARE"
    )
    reply["answer"] = (rules.PREDICTION_PREFIX if predicting else "") + text
    reply["confidence"] = confidence
    reply["sources"] = rules.build_sources(used, passages)
    reply["filters"] = {
        "planId": plan_id,
        "asOf": start.isoformat(),
        "wordingVersion": passages[0].version,
    }
    return reply
