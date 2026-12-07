"""Database work for the claims module; calls rules and other modules' public.py."""

from pathlib import Path
from uuid import UUID

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.claims import rules, views
from app.claims.models import Claim, ClaimDocument, claim_no_seq
from app.claims.schemas import DecisionRequest, RaiseClaimRequest
from app.platform.public import queue_email, write_audit
from app.policy.public import PolicyContext, get_policy_context, is_in_force
from app.shared import clock
from app.shared.auth import CurrentUser
from app.shared.errors import AppError

ALLOWED_FILE_TYPES = {".pdf", ".jpg", ".jpeg", ".png"}  # MAIN_PLAN 9.2
MAX_FILE_BYTES = 5 * 1024 * 1024  # 5 MB (MAIN_PLAN 9.2)


# The same 404 for a missing claim and another customer's claim.
def not_found() -> AppError:
    """Return the claim 404 error."""
    return AppError("NOT_FOUND", "Claim not found.", 404)


# Next human claim number from the sequence, e.g. CL-26-0388.
def next_claim_no(session: Session) -> str:
    """Return a new claim number."""
    number = session.execute(claim_no_seq.next_value()).scalar_one()
    return f"CL-26-{number:04d}"


# A claim by number, locked for update when it will change.
def find_claim(session: Session, claim_no: str, lock: bool = False) -> Claim | None:
    """Return the claim row or None."""
    query = select(Claim).where(Claim.claim_no == claim_no)
    return session.scalar(query.with_for_update() if lock else query)


# A claim the caller may see: customers only their own, staff any (404 otherwise).
def claim_for(session: Session, user: CurrentUser, claim_no: str, lock: bool = False) -> Claim:
    """Return the claim or raise 404."""
    claim = find_claim(session, claim_no, lock)
    if claim is None or (user.role == "CUSTOMER" and claim.customer_id != user.id):
        raise not_found()
    return claim


# The caller's own policy, in force on the admission date.
def policy_for_claim(session: Session, user: CurrentUser, body: RaiseClaimRequest) -> PolicyContext:
    """Return the policy context or raise 404 / 409 POLICY_NOT_IN_FORCE."""
    context = get_policy_context(session, body.policy_no)
    if context is None or context.customer_id != user.id:
        raise AppError("NOT_FOUND", "Policy not found.", 404)
    if not is_in_force(context, body.admission_date):
        raise AppError(
            "POLICY_NOT_IN_FORCE",
            f"Policy {context.policy_no} did not cover {body.admission_date.isoformat()} "
            f"(cover {context.start_date.isoformat()} to {context.end_date.isoformat()}, "
            f"status {context.status}).",
            409,
            {"policyNo": context.policy_no, "status": context.status},
        )
    return context


# POST /api/claims: register a claim and list the documents due.
def raise_claim(session: Session, user: CurrentUser, body: RaiseClaimRequest) -> dict:
    """Create the claim, its document list, an audit row and an inbox email."""
    context = policy_for_claim(session, user, body)
    other_charges = body.estimate - body.consumables - body.room_charges
    if other_charges < 0:
        raise AppError("VALIDATION_ERROR", "Consumables and room charges exceed the estimate.", 422)
    claim = Claim(
        claim_no=next_claim_no(session),
        policy_id=context.policy_id,
        policy_no=context.policy_no,
        customer_id=user.id,
        plan_id=context.plan_id,
        member_name=body.member_name,
        hospital_name=body.hospital,
        cause=body.cause,
        related_to_declared_condition=body.related_to_declared_condition,
        admission_date=body.admission_date,
        mode=body.mode,
        estimate_inr=body.estimate,
        room_charges_inr=body.room_charges,
        room_days=body.room_days,
        consumables_inr=body.consumables,
        other_charges_inr=other_charges,
        regional_median_inr=rules.DEFAULT_REGIONAL_MEDIAN_INR,
        status="INTIMATED",
        intimated_on=clock.today(),
    )
    session.add(claim)
    session.flush()
    for doc_type, status in rules.required_documents(body.mode):
        session.add(ClaimDocument(claim_id=claim.id, doc_type=doc_type, status=status))
    write_audit(
        session,
        actor_id=user.id,
        actor_role=user.role,
        action="CLAIM_RAISED",
        entity="claim",
        entity_id=claim.claim_no,
        details={"policyNo": claim.policy_no, "estimate": claim.estimate_inr},
    )
    queue_email(
        session,
        user_id=user.id,
        subject=f"Claim {claim.claim_no} registered",
        body=f"We registered your claim on policy {claim.policy_no}. "
        "Please upload the documents listed on the claim tracker.",
    )
    session.flush()
    return views.claim_view(session, claim)


# GET /api/claims: the caller's claims, newest first.
def list_own(session: Session, user: CurrentUser, page: int, size: int) -> dict:
    """Return a page of the caller's claims."""
    where = Claim.customer_id == user.id
    total = session.scalar(select(func.count()).select_from(Claim).where(where)) or 0
    rows = session.scalars(
        select(Claim)
        .where(where)
        .order_by(Claim.created_at.desc(), Claim.claim_no.desc())
        .offset((page - 1) * size)
        .limit(size)
    )
    items = [views.claim_view(session, row) for row in rows]
    return {"items": items, "page": page, "size": size, "total": total}


# GET /api/claims/{claimNo}.
def get_claim(session: Session, user: CurrentUser, claim_no: str) -> dict:
    """Return one claim the caller may see."""
    return views.claim_view(session, claim_for(session, user, claim_no))


# POST /api/claims/{claimNo}/documents: keep the file name, mark the document RECEIVED.
def upload_document(
    session: Session, user: CurrentUser, claim_no: str, doc_type: str, file_name: str, size: int
) -> dict:
    """Record the upload; run eligibility when every due document has arrived."""
    if Path(file_name).suffix.lower() not in ALLOWED_FILE_TYPES or size > MAX_FILE_BYTES:
        raise AppError("VALIDATION_ERROR", "Upload a PDF, JPG or PNG file up to 5 MB.", 422)
    claim = claim_for(session, user, claim_no, lock=True)
    document = session.scalar(
        select(ClaimDocument).where(
            ClaimDocument.claim_id == claim.id, ClaimDocument.doc_type == doc_type
        )
    )
    if document is None:
        raise AppError("VALIDATION_ERROR", f"{doc_type} is not needed for this claim.", 422)
    document.status = "RECEIVED"
    document.file_name = Path(file_name).name
    document.uploaded_at = clock.now()
    session.flush()
    statuses = [doc.status for doc in views.documents_of(session, claim)]
    if claim.status == "INTIMATED" and rules.documents_complete(statuses):
        run_eligibility(session, claim)
    write_audit(
        session,
        actor_id=user.id,
        actor_role=user.role,
        action="CLAIM_DOCUMENT_RECEIVED",
        entity="claim",
        entity_id=claim.claim_no,
        details={"type": doc_type},
    )
    return views.claim_view(session, claim)


# Move a claim from one status to the next only if it is still in the expected one (MAIN_PLAN 12.7).
def move_status(session: Session, claim: Claim, expected: str, new: str, **values) -> None:
    """Guarded UPDATE; 409 INVALID_STATE when the claim moved on."""
    changed = session.execute(
        update(Claim)
        .where(Claim.id == claim.id, Claim.status == expected)
        .values(status=new, **values)
    )
    if changed.rowcount == 0:
        raise AppError("INVALID_STATE", "This claim is not in the right state for that.", 409)
    session.refresh(claim)


# Documents complete: run the rules and park the claim in ELIGIBILITY_CHECK for a person.
def run_eligibility(session: Session, claim: Claim) -> None:
    """Compute and store the eligibility proposal."""
    context = get_policy_context(session, claim.policy_no)
    if context is None:
        raise not_found()
    found = rules.check_eligibility(
        rules.ClaimInput(
            plan_id=claim.plan_id,
            wording_version=context.wording_version,
            cover=context.cover,
            cover_since=context.cover_since,
            start_date=context.start_date,
            end_date=context.end_date,
            cancelled=context.status == "CANCELLED",
            admission_date=claim.admission_date,
            cause=claim.cause,
            related_to_declared_condition=claim.related_to_declared_condition,
            room_charges=claim.room_charges_inr,
            room_days=claim.room_days,
            consumables=claim.consumables_inr,
            other_charges=claim.other_charges_inr,
            regional_median=claim.regional_median_inr,
        )
    )
    today = clock.today()
    move_status(
        session,
        claim,
        "INTIMATED",
        "ELIGIBILITY_CHECK",
        documents_complete_on=today,
        eligibility_checked_on=today,
        eligibility={
            "proposal": found.proposal,
            "eligible": found.eligible,
            "payable": found.payable,
            "billed": found.billed,
            "reasons": found.reasons,
        },
        required_authority=found.required_authority,
    )


# GET /api/staff/claims: every open claim, oldest first.
def staff_queue(session: Session, page: int, size: int) -> dict:
    """Return a page of claims that are not decided yet."""
    where = Claim.status != "DECIDED"
    total = session.scalar(select(func.count()).select_from(Claim).where(where)) or 0
    rows = session.scalars(
        select(Claim)
        .where(where)
        .order_by(Claim.intimated_on, Claim.claim_no)
        .offset((page - 1) * size)
        .limit(size)
    )
    items = [views.queue_item(session, row) for row in rows]
    return {"items": items, "page": page, "size": size, "total": total}


# POST /api/claims/{claimNo}/decision.
def decide(session: Session, user: CurrentUser, claim_no: str, body: DecisionRequest) -> dict:
    """Record a staff decision and return the claim."""
    record_decision(session, claim_no, body.decision, body.amount, body.reason, user.id, user.role)
    claim = find_claim(session, claim_no)
    return views.claim_view(session, claim)


# A person's decision: authority checked in code, decided once, audited, customer emailed.
def record_decision(
    session: Session,
    claim_no: str,
    decision: str,
    amount: int,
    reason: str,
    decided_by: UUID,
    role: str,
) -> None:
    """Apply the decision or raise 404 / 403 AUTHORITY_EXCEEDED / 409 INVALID_STATE."""
    claim = find_claim(session, claim_no, lock=True)
    if claim is None:
        raise not_found()
    amount = 0 if decision == "REJECT" else amount
    if not rules.within_authority(role, amount, claim.required_authority):
        raise AppError(
            "AUTHORITY_EXCEEDED",
            "This claim needs a senior claims manager to decide.",
            403,
            {"requiredAuthority": "SENIOR_CLAIMS_MANAGER", "limit": rules.OFFICER_LIMIT_INR},
        )
    move_status(
        session,
        claim,
        "ELIGIBILITY_CHECK",
        "DECIDED",
        decision=decision,
        approved_amount_inr=amount,
        decision_note=reason,
        decided_by=decided_by,
        decided_role=role,
        decided_on=clock.today(),
    )
    write_audit(
        session,
        actor_id=decided_by,
        actor_role=role,
        action="CLAIM_DECIDED",
        entity="claim",
        entity_id=claim_no,
        details={"decision": decision, "amount": amount},
    )
    queue_email(
        session,
        user_id=claim.customer_id,
        subject=f"Decision on claim {claim_no}",
        body=f"Decision: {decision}. Amount: INR {amount}. Reason: {reason}",
    )
