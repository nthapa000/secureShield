"""Payments and policies API (TRACK_B 8): pay once, failures, statuses, cancel, renewal."""

from datetime import date
from uuid import uuid4

from sqlalchemy import func, select, text

from app.config import get_settings
from app.policy import service
from app.policy.models import Payment, Policy
from app.policy.public import get_policy_context, is_in_force
from tests.policy.helpers import NEHA, PRIYA, family_members, make_proposal

UPI_OK = {"method": "UPI", "upiId": "neha.kulkarni@okbank"}
UPI_DECLINED = {"method": "UPI", "upiId": "declined@okbank"}


# Pay a proposal with a key; returns the HTTP response.
def pay(client, login_as, proposal_id: str, key: str, details: dict = UPI_OK):
    headers = login_as(NEHA) | {"Idempotency-Key": key}
    return client.post(
        "/api/payments", json={"proposalId": proposal_id, **details}, headers=headers
    )


# Count rows of a table for one proposal.
def count(session, model, proposal_id: str) -> int:
    return session.scalar(
        select(func.count()).select_from(model).where(model.proposal_id == proposal_id)
    )


# Missing or invalid Idempotency-Key: 400.
def test_payment_without_idempotency_key_is_400(client, login_as):
    proposal = make_proposal(client, login_as)
    body = {"proposalId": proposal["proposalId"], **UPI_OK}
    response = client.post("/api/payments", json=body, headers=login_as(NEHA))
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "IDEMPOTENCY_KEY_REQUIRED"


# Success issues POL-HF-26-004581, 26 Nov 2026 to 25 Nov 2027, free-look 25 Dec 2026, 2026.1.
def test_success_issues_brief_policy(client, login_as, session):
    session.execute(text("alter sequence policy_no_seq restart with 4581"))
    proposal = make_proposal(client, login_as)
    body = pay(client, login_as, proposal["proposalId"], str(uuid4())).json()
    assert body["status"] == "SUCCEEDED" and body["amount"] == 23296
    assert body["policy"] == {
        "policyNo": "POL-HF-26-004581",
        "startDate": "2026-11-26",
        "endDate": "2027-11-25",
        "freeLookEnd": "2026-12-25",
    }
    detail = client.get("/api/policies/POL-HF-26-004581", headers=login_as(NEHA)).json()
    assert detail["wordingVersion"] == "2026.1" and detail["status"] == "STARTS_ON"
    assert detail["statusLabel"] == "Starts on 26 Nov 2026" and len(detail["members"]) == 3


# Same key twice: the same response, one payment, one policy.
def test_same_key_twice_returns_same_response(client, login_as, session):
    proposal_id = make_proposal(client, login_as)["proposalId"]
    key = str(uuid4())
    first = pay(client, login_as, proposal_id, key).json()
    second = pay(client, login_as, proposal_id, key).json()
    assert first == second
    assert count(session, Payment, proposal_id) == 1 and count(session, Policy, proposal_id) == 1


# Same key with a different body: 409.
def test_key_reuse_with_different_body_409(client, login_as):
    proposal_id = make_proposal(client, login_as)["proposalId"]
    key = str(uuid4())
    pay(client, login_as, proposal_id, key)
    other = pay(
        client, login_as, proposal_id, key, {"method": "CARD", "cardNumber": "4111111111111111"}
    )
    assert other.status_code == 409 and other.json()["error"]["code"] == "IDEMPOTENCY_KEY_REUSED"


# Declined UPI: FAILED payment, no policy; a new key then succeeds.
def test_declined_then_retry_with_new_key_succeeds(client, login_as, session):
    proposal_id = make_proposal(client, login_as)["proposalId"]
    failed = pay(client, login_as, proposal_id, str(uuid4()), UPI_DECLINED).json()
    assert failed["status"] == "FAILED" and failed["policy"] is None
    assert count(session, Policy, proposal_id) == 0
    retry = pay(client, login_as, proposal_id, str(uuid4())).json()
    assert retry["status"] == "SUCCEEDED" and count(session, Policy, proposal_id) == 1


# A second key after success: 409 ALREADY_PAID with the policy number.
def test_second_key_after_success_already_paid(client, login_as):
    proposal_id = make_proposal(client, login_as)["proposalId"]
    first = pay(client, login_as, proposal_id, str(uuid4())).json()
    second = pay(client, login_as, proposal_id, str(uuid4()))
    assert second.status_code == 409 and second.json()["error"]["code"] == "ALREADY_PAID"
    assert second.json()["error"]["details"]["policyNo"] == first["policy"]["policyNo"]


# A referred proposal cannot be paid.
def test_referred_proposal_cannot_pay(client, login_as):
    heart = {"code": "HEART_DISEASE", "details": "", "sinceYear": 2024}
    proposal_id = make_proposal(client, login_as, family_members(heart))["proposalId"]
    response = pay(client, login_as, proposal_id, str(uuid4()))
    assert (
        response.status_code == 409 and response.json()["error"]["code"] == "PROPOSAL_NOT_ACCEPTED"
    )


# Someone else's proposal: 404.
def test_other_customers_proposal_payment_is_404(client, login_as):
    proposal_id = make_proposal(client, login_as)["proposalId"]
    headers = login_as(PRIYA) | {"Idempotency-Key": str(uuid4())}
    response = client.post(
        "/api/payments", json={"proposalId": proposal_id, **UPI_OK}, headers=headers
    )
    assert response.status_code == 404


# Neha's seeded Care Plus: active, renewal in 49 days, reminder 14 Dec 2026, grace 12 Feb 2027.
def test_care_plus_renewal_block(client, login_as):
    body = client.get("/api/policies/POL-HF-25-001207", headers=login_as(NEHA)).json()
    assert body["status"] == "ACTIVE" and body["planName"] == "Care Plus"
    assert body["renewal"] == {
        "daysToRenewal": 49,
        "reminderDate": "2026-12-14",
        "renewNowAvailable": True,
        "graceEnd": "2027-02-12",
    }


# Another customer's policy is 404, never 403.
def test_other_customers_policy_is_404(client, login_as):
    response = client.get("/api/policies/POL-HF-25-003108", headers=login_as(NEHA))
    assert response.status_code == 404


# Cancel on 5 Dec 2026 after paying 23,296: 10 days, risk 638, refund 22,658.
def test_cancel_in_free_look_refund(client, login_as, monkeypatch):
    proposal_id = make_proposal(client, login_as)["proposalId"]
    policy_no = pay(client, login_as, proposal_id, str(uuid4())).json()["policy"]["policyNo"]
    monkeypatch.setattr(get_settings(), "demo_today", date(2026, 12, 5))
    body = client.post(f"/api/policies/{policy_no}/cancel", json={}, headers=login_as(NEHA)).json()
    assert (body["daysInForce"], body["riskPremium"], body["refund"]) == (10, 638, 22658)
    again = client.post(f"/api/policies/{policy_no}/cancel", json={}, headers=login_as(NEHA))
    assert again.status_code == 409


# With a claim on the policy the refund is 0.
def test_cancel_with_claim_refunds_nothing(client, login_as, monkeypatch):
    proposal_id = make_proposal(client, login_as)["proposalId"]
    policy_no = pay(client, login_as, proposal_id, str(uuid4())).json()["policy"]["policyNo"]
    monkeypatch.setattr(service, "policy_has_claims", lambda session, policy_id: True)
    body = client.post(f"/api/policies/{policy_no}/cancel", json={}, headers=login_as(NEHA)).json()
    assert body["refund"] == 0


# On 26 Dec 2026 the free-look is over: 409.
def test_cancel_after_free_look_is_409(client, login_as, monkeypatch):
    proposal_id = make_proposal(client, login_as)["proposalId"]
    policy_no = pay(client, login_as, proposal_id, str(uuid4())).json()["policy"]["policyNo"]
    monkeypatch.setattr(get_settings(), "demo_today", date(2026, 12, 26))
    response = client.post(f"/api/policies/{policy_no}/cancel", json={}, headers=login_as(NEHA))
    assert response.json()["error"]["code"] == "FREE_LOOK_OVER"


# Renewal quote for Care Plus (open: 49 days left) prices Neha at 35 for the next term.
def test_renewal_quote_for_care_plus(client, login_as):
    response = client.post("/api/policies/POL-HF-25-001207/renewal-quote", headers=login_as(NEHA))
    assert response.status_code == 200 and response.json()["quoteRef"].startswith("OI-CP-10L-")


# The shared context is real data and in force on the demo date.
def test_neha_policy_is_in_force_on_demo_date(session):
    ctx = get_policy_context(session, "POL-HF-25-001207")
    assert ctx.plan_id == "OI-CP" and is_in_force(ctx, date(2026, 11, 25))
