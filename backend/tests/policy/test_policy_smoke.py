"""Policy smoke tests (Phase 0 stubs; owner: Track B)."""

from datetime import date

from app.policy.public import get_policy_context, is_in_force


# Neha's stub policy is in force on the demo date.
def test_neha_policy_is_in_force_on_demo_date(session):
    ctx = get_policy_context(session, "POL-HF-25-001207")
    assert is_in_force(ctx, date(2026, 11, 25))


# Paying without an Idempotency-Key is refused.
def test_payment_without_idempotency_key_is_400(client, login_as):
    response = client.post("/api/payments", json={}, headers=login_as("neha.kulkarni@example.com"))
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "IDEMPOTENCY_KEY_REQUIRED"
