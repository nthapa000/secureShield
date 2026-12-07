"""The model only phrases the reason; code checks it and falls back to the template."""

from uuid import uuid4

from app.agents import explain
from app.ai_gateway.providers import fake
from app.config import get_settings

DRAFT = "Policy in force 679 days; consumables of INR 12500 are not payable under Care Plus."


# With the fake model the phrased reason is accepted when it adds no new numbers.
def test_phrased_reason_is_used_when_numbers_match(session, monkeypatch):
    phrased = {"reason": "Consumables of INR 12500 are not payable; in force 679 days."}
    monkeypatch.setitem(fake.FAKE_HANDLERS, "agents/eligibility_explain", lambda v: phrased)
    assert explain.phrase_reason(session, uuid4(), DRAFT) == phrased["reason"]


# A number the code did not give the model sends us back to the template reason.
def test_invented_number_falls_back_to_the_template(session, monkeypatch):
    bad = {"reason": "Consumables of INR 99999 are not payable."}
    monkeypatch.setitem(fake.FAKE_HANDLERS, "agents/eligibility_explain", lambda v: bad)
    assert explain.phrase_reason(session, uuid4(), DRAFT) == DRAFT


# A promise word in the phrased reason is refused too.
def test_promise_word_falls_back_to_the_template(session, monkeypatch):
    bad = {"reason": "Payment of INR 12500 is guaranteed."}
    monkeypatch.setitem(fake.FAKE_HANDLERS, "agents/eligibility_explain", lambda v: bad)
    assert explain.phrase_reason(session, uuid4(), DRAFT) == DRAFT


# Model down: the proposal still has a reason (the template), no error reaches the caller.
def test_down_model_falls_back_to_the_template(session, monkeypatch):
    monkeypatch.setattr(get_settings(), "llm_provider", "down")
    assert explain.phrase_reason(session, uuid4(), DRAFT) == DRAFT
