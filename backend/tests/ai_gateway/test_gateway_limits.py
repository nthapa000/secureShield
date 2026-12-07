"""Gateway behaviour: rate limit, budgets, retry on invalid output, trace logging."""

from decimal import Decimal
from uuid import uuid4

import pytest
from sqlalchemy import select

import app.advisor.fakes  # noqa: F401  (registers the fake)
from app.advisor.schemas import ExtractedNeed
from app.ai_gateway import public as gateway
from app.ai_gateway.models import AiInteraction
from app.ai_gateway.providers import fake
from app.config import get_settings


# Add finished requests for a user so the limits have something to count.
def add_calls(session, user_id, count, tokens=0, cost="0"):
    for _ in range(count):
        session.add(
            AiInteraction(
                user_id=user_id,
                module="advisor",
                input_masked="x",
                outcome="ok",
                input_tokens=tokens,
                cost_usd=Decimal(cost),
            )
        )
    session.flush()


# RATE-1: ten calls in the last minute are fine, the eleventh is refused with 429.
def test_eleventh_call_in_a_minute_is_rate_limited(session):
    user = uuid4()
    add_calls(session, user, 10)
    with pytest.raises(gateway.RateLimited) as caught:
        gateway.start_trace(session, "advisor", user, "hello", 1000)
    assert caught.value.status == 429 and caught.value.code == "RATE_LIMITED"
    gateway.start_trace(session, "advisor", uuid4(), "hello", 1000)  # another user is fine


# BUDGET-1: the per-user daily token budget stops further calls.
def test_daily_token_budget_blocks_the_user(session):
    user = uuid4()
    add_calls(session, user, 1, tokens=get_settings().ai_daily_tokens_per_user)
    with pytest.raises(gateway.RateLimited) as caught:
        gateway.start_trace(session, "advisor", user, "hello", 1000)
    assert caught.value.code == "AI_BUDGET_EXCEEDED"


# BUDGET-1: the global daily USD budget stops everyone.
def test_daily_usd_budget_blocks_everyone(session):
    add_calls(session, uuid4(), 1, cost=str(get_settings().llm_daily_budget_usd))
    with pytest.raises(gateway.RateLimited) as caught:
        gateway.start_trace(session, "advisor", uuid4(), "hello", 1000)
    assert caught.value.code == "AI_BUDGET_EXCEEDED"


# Invalid output is retried exactly once, and the retry carries the validation error.
def test_invalid_output_is_retried_once_then_unavailable(session, monkeypatch):
    seen = []

    def bad_handler(variables):
        seen.append(dict(variables))
        return {"cover": "not a number"}

    monkeypatch.setitem(fake.FAKE_HANDLERS, "advisor/extract_need", bad_handler)
    trace = gateway.start_trace(session, "advisor", uuid4(), "hello", 1000)
    with pytest.raises(gateway.AiUnavailable) as caught:
        gateway.complete(trace, "advisor/extract_need", {"message": "x"}, ExtractedNeed, "small")
    assert caught.value.reason == "invalid_output"
    assert len(seen) == 2
    assert "validation_error" not in seen[0]
    assert "cover" in seen[1]["validation_error"]


# The canary in model output is treated as invalid output and counted as OUT-7.
def test_canary_in_output_is_blocked(session, monkeypatch):
    leak = {"cover": 1000000, "note": gateway.guards.CANARY}
    monkeypatch.setitem(fake.FAKE_HANDLERS, "advisor/extract_need", lambda variables: leak)
    trace = gateway.start_trace(session, "advisor", uuid4(), "hello", 1000)
    with pytest.raises(gateway.AiUnavailable):
        gateway.complete(trace, "advisor/extract_need", {"message": "x"}, ExtractedNeed, "small")
    assert "OUT-7" in trace.guard_hits


# finish_trace stores the masked input, never the raw PAN, plus tokens and cost.
def test_finish_trace_stores_masked_input_and_usage(session):
    user = uuid4()
    trace = gateway.start_trace(session, "advisor", user, "my pan is ABCDE1234F", 1000)
    trace.input_tokens, trace.output_tokens, trace.cost_usd = 120, 30, Decimal("0.001")
    gateway.finish_trace(session, trace, output={"ok": True}, outcome="ok")
    session.flush()
    row = session.scalars(select(AiInteraction).where(AiInteraction.user_id == user)).one()
    assert "ABCDE1234F" not in row.input_masked and "ABCDE****F" in row.input_masked
    assert "IN-3" in row.guard_hits
    assert (row.input_tokens, row.output_tokens, row.cost_usd) == (120, 30, Decimal("0.001"))
