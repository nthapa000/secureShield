"""Proposal API (TRACK_B 8): scenario 8 and 9, KYC, expiry, declarations, price, ownership."""

from sqlalchemy import update

from app.identity.models import CustomerProfile
from app.pricing.models import Quote
from app.pricing.public import MemberAge
from app.proposal.public import screen_need
from tests.policy.helpers import (
    NEHA,
    PRIYA,
    family_members,
    make_proposal,
    make_quote,
    proposal_body,
)

NEHA_ID = "00000000-0000-4000-8000-000000000001"


# Scenario 8: hypertension accepted, standard wait, no loading; total 23,296; can pay.
def test_scenario_8_hypertension_accepted(client, login_as):
    body = make_proposal(client, login_as)
    assert body["status"] == "ACCEPTED" and body["canPay"] is True
    assert body["totalPayable"] == 23296
    assert body["reasons"][0]["rule"] == "OTHER_CONDITION"
    assert "no extra premium" in body["reasons"][0]["message"]


# Scenario 9a: heart disease in the last 5 years is referred and cannot pay.
def test_scenario_9_heart_disease_referred(client, login_as):
    heart = {"code": "HEART_DISEASE", "details": "", "sinceYear": 2024}
    body = make_proposal(client, login_as, family_members(heart))
    assert body["status"] == "REFERRED" and body["canPay"] is False


# Scenario 9b: a 70-year-old adult is declined for entry age.
def test_scenario_9_adult_aged_70_declined(client, login_as):
    members = family_members()
    members[1]["dob"] = "1956-11-25"
    body = make_proposal(client, login_as, members)
    assert body["status"] == "DECLINED"
    assert any(reason["rule"] == "ADULT_ENTRY_AGE" for reason in body["reasons"])


# KYC not verified: 409.
def test_kyc_pending_is_409(client, login_as, session):
    headers = login_as(NEHA)
    quote_ref = make_quote(client, headers)
    session.execute(
        update(CustomerProfile)
        .where(CustomerProfile.user_id == NEHA_ID)
        .values(kyc_status="PENDING")
    )
    response = client.post("/api/proposals", json=proposal_body(quote_ref), headers=headers)
    assert response.status_code == 409 and response.json()["error"]["code"] == "KYC_NOT_VERIFIED"


# An expired quote: 409.
def test_expired_quote_is_409(client, login_as, session):
    headers = login_as(NEHA)
    quote_ref = make_quote(client, headers)
    session.execute(
        update(Quote).where(Quote.quote_ref == quote_ref).values(valid_till="2026-01-01")
    )
    response = client.post("/api/proposals", json=proposal_body(quote_ref), headers=headers)
    assert response.json()["error"]["code"] == "QUOTE_EXPIRED"


# An unticked declaration: 422.
def test_unticked_declaration_is_422(client, login_as):
    headers = login_as(NEHA)
    body = proposal_body(make_quote(client, headers))
    body["declarations"]["wordingRead"] = False
    assert client.post("/api/proposals", json=body, headers=headers).status_code == 422


# Ages from dob change the price: 409 PRICE_CHANGED with the new total.
def test_ages_changed_is_price_changed(client, login_as):
    headers = login_as(NEHA)
    members = family_members()
    members[0]["dob"] = "1985-01-01"  # 41: another age band
    response = client.post(
        "/api/proposals", json=proposal_body(make_quote(client, headers), members), headers=headers
    )
    assert response.status_code == 409 and response.json()["error"]["code"] == "PRICE_CHANGED"
    assert "newTotal" in response.json()["error"]["details"]


# Another customer's quote is 404, and so is another customer's proposal.
def test_other_customers_quote_and_proposal_are_404(client, login_as):
    quote_ref = make_quote(client, login_as(NEHA))
    response = client.post("/api/proposals", json=proposal_body(quote_ref), headers=login_as(PRIYA))
    assert response.status_code == 404
    proposal = make_proposal(client, login_as)
    other = client.get(f"/api/proposals/{proposal['proposalId']}", headers=login_as(PRIYA))
    assert other.status_code == 404


# Markup in a name is refused.
def test_markup_in_name_is_422(client, login_as):
    headers = login_as(NEHA)
    members = family_members()
    members[0]["fullName"] = "<script>alert(1)</script>"
    body = proposal_body(make_quote(client, headers), members)
    assert client.post("/api/proposals", json=body, headers=headers).status_code == 422


# The advisor's screen: a serious condition gives a referral note, no diagnosis.
def test_screen_need_serious_condition_note():
    notes = screen_need([MemberAge("self", 35)], 1000000, True)
    assert notes and "not a diagnosis" in notes[0].message
