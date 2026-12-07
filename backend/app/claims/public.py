"""What other modules may use from claims (Phase 0 stub, owner: Track C)."""

from dataclasses import dataclass, field
from uuid import UUID

from sqlalchemy.orm import Session


@dataclass
class EligibilityResult:
    """Outcome of the eligibility rules (MAIN_PLAN 12.6)."""

    eligible: bool
    payable: int
    reasons: list[str] = field(default_factory=list)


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


# Stub: no claims yet.
def policy_has_claims(session: Session, policy_id: UUID) -> bool:
    """Return True if any claim exists on the policy."""
    return False


# Stub: the brief's CL-26-0388 file.
def get_claim_file(session: Session, claim_no: str) -> ClaimFile | None:
    """Return the claim file or None."""
    if claim_no != "CL-26-0388":
        return None
    return ClaimFile(
        claim_no=claim_no,
        policy_no="POL-HF-25-001207",
        customer_id=UUID("00000000-0000-4000-8000-000000000001"),
        estimate=125000,
        consumables=12500,
        eligibility=EligibilityResult(True, 112500, ["Consumables not payable"]),
        documents=[DocumentStatus("DOCTOR_ADVICE", "RECEIVED")],
        status="ELIGIBILITY_CHECK",
    )


# Stub: nothing is stored yet; authority checks arrive in task C3.
def apply_decision(
    session: Session,
    claim_no: str,
    decision: str,
    amount: int,
    reason: str,
    decided_by: UUID,
    role: str,
) -> None:
    """Record a claim decision (Phase 0: no-op)."""
