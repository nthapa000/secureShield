"""What other modules may use from claims (signatures frozen in Phase 0; owner: Track C)."""

from dataclasses import dataclass, field
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.claims import service, views
from app.claims.models import Claim


@dataclass
class EligibilityResult:
    """Outcome of the eligibility rules (MAIN_PLAN 12.6)."""

    eligible: bool
    payable: int
    reasons: list[str] = field(default_factory=list)
    proposal: str = ""  # APPROVE_FULL, APPROVE_PARTIAL, REJECT or REFER_MEDICAL_REVIEW


@dataclass
class DocumentStatus:
    """One required claim document and whether it arrived."""

    doc_type: str
    status: str


@dataclass
class ClaimFile:
    """Everything an agent needs to read about a claim."""

    claim_no: str
    policy_no: str
    customer_id: UUID
    estimate: int
    consumables: int
    eligibility: EligibilityResult | None
    documents: list[DocumentStatus]
    status: str
    plan_id: str = ""


# True when any claim was raised on the policy (free-look refund rule).
def policy_has_claims(session: Session, policy_id: UUID) -> bool:
    """Return True if any claim exists on the policy."""
    return session.scalar(select(Claim.id).where(Claim.policy_id == policy_id).limit(1)) is not None


# The claim file from the tables, or None for an unknown number.
def get_claim_file(session: Session, claim_no: str) -> ClaimFile | None:
    """Return the claim file or None."""
    claim = service.find_claim(session, claim_no)
    if claim is None:
        return None
    found = claim.eligibility
    eligibility = None
    if found:
        eligibility = EligibilityResult(
            found["eligible"], found["payable"], found["reasons"], found["proposal"]
        )
    documents = [
        DocumentStatus(doc.doc_type, doc.status) for doc in views.documents_of(session, claim)
    ]
    return ClaimFile(
        claim_no=claim.claim_no,
        policy_no=claim.policy_no,
        customer_id=claim.customer_id,
        estimate=claim.estimate_inr,
        consumables=claim.consumables_inr,
        eligibility=eligibility,
        documents=documents,
        status=claim.status,
        plan_id=claim.plan_id,
    )


# A person's decision (APPROVE, PARTIAL or REJECT) with the same authority check as the API.
def apply_decision(
    session: Session,
    claim_no: str,
    decision: str,
    amount: int,
    reason: str,
    decided_by: UUID,
    role: str,
) -> None:
    """Record a claim decision; raises 404, 403 AUTHORITY_EXCEEDED or 409 INVALID_STATE."""
    service.record_decision(session, claim_no, decision, amount, reason, decided_by, role)
