"""AI gateway smoke tests: fake provider, down provider, kill switch."""

from uuid import uuid4

import pytest

import app.advisor.fakes  # noqa: F401  (registers the fake)
from app.advisor.schemas import ExtractedNeed
from app.ai_gateway import public as gateway
from app.ai_gateway.seed import seed
from app.config import get_settings


# The fake provider returns the registered handler's answer.
def test_fake_provider_returns_registered_answer(session):
    trace = gateway.start_trace(session, "advisor", uuid4(), "family of 3", 1000)
    need = gateway.complete(trace, "advisor/extract_need", {"message": "x"}, ExtractedNeed, "small")
    assert need.cover == 1000000


# Down provider raises AiUnavailable("timeout") so features can fall back.
def test_down_provider_raises_timeout(session, monkeypatch):
    monkeypatch.setattr(get_settings(), "llm_provider", "down")
    trace = gateway.start_trace(session, "advisor", uuid4(), "hi", 1000)
    with pytest.raises(gateway.AiUnavailable) as caught:
        gateway.complete(trace, "advisor/extract_need", {"message": "x"}, ExtractedNeed, "small")
    assert caught.value.reason == "timeout"


# Switching a module off makes start_trace raise kill_switch.
def test_kill_switch_blocks_start_trace(session):
    seed(session)
    session.get(gateway.AiSwitch, "advisor").enabled = False
    with pytest.raises(gateway.AiUnavailable) as caught:
        gateway.start_trace(session, "advisor", uuid4(), "hi", 1000)
    assert caught.value.reason == "kill_switch"


# Over-long input is refused with 413.
def test_input_over_limit_is_rejected(session):
    with pytest.raises(gateway.InputTooLong):
        gateway.start_trace(session, "advisor", uuid4(), "x" * 1001, 1000)
