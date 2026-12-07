"""Knowledge smoke tests (Phase 0 stubs; owner: Track C)."""

from datetime import date

from app.config import get_settings
from app.knowledge.public import wording_version_in_force


# Family Shield switched wording on 2026-04-01 (MAIN_PLAN 18.3 stub rule).
def test_family_shield_wording_changes_in_april_2026(session):
    assert wording_version_in_force(session, "BG-FS", date(2026, 3, 31)) == "2025.2"
    assert wording_version_in_force(session, "BG-FS", date(2026, 4, 1)) == "2026.1"


# The ask endpoint answers from the fake and falls back when the model is down.
def test_ask_answers_then_falls_back(client, login_as, monkeypatch):
    headers = login_as("neha.kulkarni@example.com")
    assert (
        client.post(
            "/api/ai/knowledge/ask", json={"question": "waiting period?"}, headers=headers
        ).json()["mode"]
        == "ANSWER"
    )
    monkeypatch.setattr(get_settings(), "llm_provider", "down")
    assert (
        client.post(
            "/api/ai/knowledge/ask", json={"question": "waiting period?"}, headers=headers
        ).json()["mode"]
        == "FALLBACK"
    )
