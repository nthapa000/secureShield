"""Phrase a proposal reason with the small model; code checks it and falls back to the draft."""

from uuid import UUID

from sqlalchemy.orm import Session

from app.agents.schemas import Phrase
from app.ai_gateway import guards
from app.ai_gateway import public as gateway

MAX_NOTE_CHARS = 2000  # the draft is built by code, so this cap is never user-controlled


# The model only rewrites the wording; any new number or promise word means we keep the draft.
def phrase_reason(session: Session, user_id: UUID, draft_reason: str) -> str:
    """Return the model's wording when it passes the guards, else the draft reason."""
    try:
        trace = gateway.start_trace(session, "agents", user_id, draft_reason, MAX_NOTE_CHARS)
        phrase = gateway.complete(
            trace, "agents/eligibility_explain", {"draft_reason": draft_reason}, Phrase, "small"
        )
    except (gateway.AiUnavailable, gateway.RateLimited, gateway.InputTooLong):
        return draft_reason
    ok = guards.numbers_subset(phrase.reason, draft_reason) and not guards.has_promise_words(
        phrase.reason
    )
    outcome = "ok" if ok else "invalid"
    gateway.finish_trace(session, trace, output={"reason": phrase.reason}, outcome=outcome)
    return phrase.reason if ok else draft_reason
