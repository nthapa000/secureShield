"""Turn claim rows into the MAIN_PLAN 9.2 JSON shapes (camelCase dicts)."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.claims import rules
from app.claims.models import Claim, ClaimDocument
from app.identity.public import get_customer


# The claim's documents in the order the brief lists them.
def documents_of(session: Session, claim: Claim) -> list[ClaimDocument]:
    """Return the claim's document rows."""
    rows = session.scalars(select(ClaimDocument).where(ClaimDocument.claim_id == claim.id))
    order = [doc_type for doc_type, _ in rules.required_documents(claim.mode)]
    return sorted(rows, key=lambda row: order.index(row.doc_type))


# Four tracker steps, each DONE with its date or PENDING.
def tracker(claim: Claim) -> list[dict]:
    """Return the tracker steps for a claim."""
    dates = [
        claim.intimated_on,
        claim.documents_complete_on,
        claim.eligibility_checked_on,
        claim.decided_on,
    ]
    return [
        {"step": step, "status": "DONE" if done_on else "PENDING", "date": done_on}
        for step, done_on in zip(rules.TRACKER_STEPS, dates, strict=True)
    ]


# The stored eligibility without engine-only fields, or None before the check ran.
def eligibility_view(claim: Claim) -> dict | None:
    """Return {eligible, payable, reasons, proposal} or None."""
    found = claim.eligibility
    if not found:
        return None
    return {
        "eligible": found["eligible"],
        "payable": found["payable"],
        "reasons": found["reasons"],
        "proposal": found["proposal"],
    }


# The person's decision, or None while the claim is still open.
def decision_view(claim: Claim) -> dict | None:
    """Return {decision, amount, reason, decidedOn} or None."""
    if claim.decision is None:
        return None
    return {
        "decision": claim.decision,
        "amount": claim.approved_amount_inr,
        "reason": claim.decision_note,
        "decidedOn": claim.decided_on,
    }


# Full claim shape for POST /claims, GET /claims/{claimNo} and document uploads.
def claim_view(session: Session, claim: Claim) -> dict:
    """Return the claim with tracker, documents, eligibility and decision."""
    documents = [
        {"type": doc.doc_type, "status": doc.status, "fileName": doc.file_name}
        for doc in documents_of(session, claim)
    ]
    return {
        "claimNo": claim.claim_no,
        "policyNo": claim.policy_no,
        "planName": rules.PLAN_NAMES.get(claim.plan_id, claim.plan_id),
        "memberName": claim.member_name,
        "hospital": claim.hospital_name,
        "admissionDate": claim.admission_date,
        "mode": claim.mode,
        "cause": claim.cause,
        "estimate": claim.estimate_inr,
        "consumables": claim.consumables_inr,
        "status": claim.status,
        "tracker": tracker(claim),
        "documents": documents,
        "eligibility": eligibility_view(claim),
        "requiredAuthority": claim.required_authority,
        "decision": decision_view(claim),
    }


# One row of the staff queue (MAIN_PLAN 9.2 GET /api/staff/claims).
def queue_item(session: Session, claim: Claim) -> dict:
    """Return the queue shape for a claim."""
    return {
        "claimNo": claim.claim_no,
        "customerName": get_customer(session, claim.customer_id).full_name,
        "planName": rules.PLAN_NAMES.get(claim.plan_id, claim.plan_id),
        "estimate": claim.estimate_inr,
        "eligibility": eligibility_view(claim),
        "requiredAuthority": claim.required_authority,
        "status": claim.status,
        "waitingSince": claim.intimated_on,
    }
