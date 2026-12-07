"""Claims smoke tests (Phase 0 stubs; owner: Track C)."""

from app.claims.public import get_claim_file, policy_has_claims


# The stub has the brief's CL-26-0388 and no other claim.
def test_stub_claim_file_exists_only_for_0388(session):
    assert get_claim_file(session, "CL-26-0388").estimate == 125000
    assert get_claim_file(session, "CL-26-9999") is None


# Stub: no policy has claims yet.
def test_policy_has_no_claims_in_stub(session):
    from uuid import uuid4

    assert policy_has_claims(session, uuid4()) is False
