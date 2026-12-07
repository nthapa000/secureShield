"""Proposal smoke tests (Phase 0 stubs; owner: Track B)."""

from app.pricing.public import MemberAge
from app.proposal.public import screen_need


# The stub screen returns no notes until task B1.
def test_screen_need_stub_returns_no_notes():
    assert screen_need([MemberAge("self", 35)], 1000000, False) == []


# Submitting a proposal returns the accepted example.
def test_submit_proposal_stub_is_accepted(client, login_as):
    response = client.post("/api/proposals", json={}, headers=login_as("neha.kulkarni@example.com"))
    assert response.status_code == 201 and response.json()["status"] == "ACCEPTED"
