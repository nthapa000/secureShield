"""Fakes for agents: an in-memory ClaimSource and the fake model handler (no key, no database)."""

from uuid import UUID

from app.agents.sources import ClaimView, DocumentView, Eligibility, PolicyView
from app.ai_gateway.public import register_fake


# In-memory source used by tests and by the eval's dataset source.
class StaticSource:
    """ClaimSource backed by dictionaries; remembers applied decisions."""

    def __init__(self, claims=None, documents=None, policies=None):
        self.claims: dict[str, ClaimView] = claims or {}
        self.documents: dict[str, list[DocumentView]] = documents or {}
        self.policies: dict[str, PolicyView] = policies or {}
        self.applied: list[tuple[str, str, int, UUID]] = []

    # The brief's CL-26-0388: Care Plus, consumables not payable, pay 1,12,500.
    @classmethod
    def golden_0388(cls) -> "StaticSource":
        claim = ClaimView(
            "CL-26-0388",
            "POL-HF-25-001207",
            "OI-CP",
            Eligibility(
                "APPROVE_PARTIAL", 112500, 125000, ["NON_PAYABLE_CONSUMABLES: INR 12500 deducted"]
            ),
        )
        policy = PolicyView("POL-HF-25-001207", "OI-CP", "Care Plus", "2025.1", 49)
        docs = [
            DocumentView("HEALTH_CARD_OR_ID", "RECEIVED"),
            DocumentView("DISCHARGE_SUMMARY", "DUE_AFTER_DISCHARGE"),
        ]
        return cls({claim.claim_no: claim}, {claim.claim_no: docs}, {policy.policy_no: policy})

    def claim(self, claim_no):
        return self.claims.get(claim_no)

    def policy(self, policy_no):
        return self.policies.get(policy_no)

    def documents_of(self, claim_no):
        return self.documents.get(claim_no, [])

    # Returns the section the question is about, with the policy's wording version.
    def search(self, query, plan_name, wording_version):
        section = "Waiting periods" if "waiting" in query else "Non-payable items"
        return [f"{plan_name} Policy Wording / {section} / {wording_version}"]

    def apply_decision(self, claim_no, decision, amount, reason, decided_by, role):
        self.applied.append((claim_no, decision, amount, decided_by))


# The fake model repeats the draft reason; real phrasing needs a key.
def fake_eligibility_explain(variables: dict) -> dict:
    """Return the draft reason unchanged."""
    return {"reason": variables.get("draft_reason", "")}


register_fake("agents/eligibility_explain", fake_eligibility_explain)
