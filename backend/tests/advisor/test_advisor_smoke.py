"""Advisor smoke tests: the endpoint answers from the fake and falls back when down."""

from app.config import get_settings

BODY = {"message": "Me 35, wife 33, son 6. Pune, 10 lakh, under 25000"}


# With the fake provider the advisor recommends.
def test_advisor_answers_from_fake(client, login_as):
    response = client.post(
        "/api/ai/advisor", json=BODY, headers=login_as("neha.kulkarni@example.com")
    )
    assert response.json()["mode"] == "RECOMMEND"


# With the down provider the advisor returns FALLBACK, not an error.
def test_advisor_falls_back_when_model_is_down(client, login_as, monkeypatch):
    monkeypatch.setattr(get_settings(), "llm_provider", "down")
    response = client.post(
        "/api/ai/advisor", json=BODY, headers=login_as("neha.kulkarni@example.com")
    )
    assert response.status_code == 200 and response.json()["mode"] == "FALLBACK"
