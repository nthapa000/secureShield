"""Fake LLM handlers for the knowledge assistant: deterministic, no API key needed."""

from app.ai_gateway.public import register_fake


# Always answers with the waiting-period example from the brief.
def fake_answer(variables: dict) -> dict:
    """Return a grounded answer citing chunk c1."""
    return {
        "answer": "Conditions you declared at purchase are covered after 24 months of continuous "
        "cover. A 30-day initial waiting period also applies to illness claims, but not "
        "to accidents.",
        "used_ids": ["c1"],
        "answerable": True,
    }


register_fake("knowledge/answer", fake_answer)
