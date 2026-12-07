"""Policy database work: pay once and issue once (MAIN_PLAN 12.3), list, cancel, renew."""

import hashlib
import json
from datetime import date

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.claims.public import policy_has_claims
from app.knowledge.public import wording_version_in_force
from app.platform.public import queue_email, write_audit
from app.policy import rules, sandbox
from app.policy.models import (
    Cancellation,
    Payment,
    Policy,
    PolicyMember,
    gateway_ref_seq,
    policy_no_seq,
)
from app.policy.schemas import CancelOut, PaymentOut, PaymentRequest, RenewalQuoteOut
from app.pricing.public import MemberAge, create_quote
from app.proposal.public import AcceptedProposal, get_accepted_proposal_for_update
from app.shared import clock
from app.shared.auth import CurrentUser
from app.shared.errors import AppError


# sha256 of the canonical JSON body: same key with a different body is a reuse (409).
def request_hash(body: PaymentRequest) -> str:
    """Return the hash of the request body."""
    canonical = json.dumps(body.model_dump(mode="json"), sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode()).hexdigest()


# POST /api/payments, exactly as MAIN_PLAN 12.3, inside the request's one transaction.
def pay(session: Session, user: CurrentUser, key: str, body: PaymentRequest) -> dict:
    """Charge once and issue once; replay the stored response for the same key."""
    proposal = get_accepted_proposal_for_update(session, body.proposal_id, user.id)  # row lock
    body_hash = request_hash(body)
    existing = session.scalar(select(Payment).where(Payment.idempotency_key == key))
    if existing is not None:
        if existing.request_hash != body_hash or existing.customer_id != user.id:
            raise AppError(
                "IDEMPOTENCY_KEY_REUSED", "This payment key was used for a different payment.", 409
            )
        return existing.response
    issued = session.scalar(
        select(Policy.policy_no).where(Policy.proposal_id == proposal.proposal_id)
    )
    if issued is not None:
        raise AppError("ALREADY_PAID", "This proposal is already paid.", 409, {"policyNo": issued})
    sequence = session.execute(select(gateway_ref_seq.next_value())).scalar_one()
    result = sandbox.charge(body.method, body.detail(), proposal.total, sequence)
    payment = Payment(
        proposal_id=proposal.proposal_id,
        customer_id=user.id,
        idempotency_key=key,
        request_hash=body_hash,
        method=body.method,
        amount_inr=proposal.total,
        status="SUCCEEDED" if result.succeeded else "FAILED",
        gateway_ref=result.gateway_ref,
        failure_reason=result.failure_reason,
        response={},
    )
    session.add(payment)
    session.flush()
    policy = issue_policy(session, user, proposal) if result.succeeded else None
    response = PaymentOut(
        payment_id=payment.id,
        status=payment.status,
        amount=payment.amount_inr,
        method=payment.method,
        gateway_ref=payment.gateway_ref,
        failure_reason=payment.failure_reason,
        policy=None
        if policy is None
        else {
            "policy_no": policy.policy_no,
            "start_date": policy.start_date,
            "end_date": policy.end_date,
            "free_look_end": policy.free_look_end,
        },
    ).model_dump(by_alias=True, mode="json")
    payment.response = response
    write_audit(
        session,
        actor_id=user.id,
        actor_role=user.role,
        action=f"payment.{payment.status.lower()}",
        entity="payment",
        entity_id=str(payment.id),
        details={"proposalId": str(proposal.proposal_id), "amount": payment.amount_inr},
    )
    return response


# The old policy a renewal continues (same customer only).
def renewed_policy(session: Session, user: CurrentUser, policy_no: str | None) -> Policy | None:
    """Return the customer's policy being renewed, or None."""
    if policy_no is None:
        return None
    return session.scalar(
        select(Policy).where(Policy.policy_no == policy_no, Policy.customer_id == user.id)
    )


# Insert the policy, its members, the audit row and the inbox email (same transaction).
def issue_policy(session: Session, user: CurrentUser, proposal: AcceptedProposal) -> Policy:
    """Create the policy for a successful payment."""
    today = clock.today()
    old = renewed_policy(session, user, proposal.renewal_of_policy_no)
    dates = rules.term_dates(today, old.end_date if old else None)
    cover_since = old.cover_since if old else dates.start
    wording = (
        old.wording_version
        if old
        else wording_version_in_force(session, proposal.plan_id, cover_since)
    )
    sequence = session.execute(select(policy_no_seq.next_value())).scalar_one()
    nominee = proposal.nominee
    policy = Policy(
        policy_no=rules.policy_number(today, sequence),
        proposal_id=proposal.proposal_id,
        customer_id=user.id,
        plan_id=proposal.plan_id,
        sum_insured=proposal.cover,
        start_date=dates.start,
        end_date=dates.end,
        cover_since=cover_since,
        free_look_end=dates.free_look_end,
        premium_paid_inr=proposal.total,
        state="ISSUED",
        wording_version=wording,
        renewal_of_policy_no=old.policy_no if old else None,
        nominee={
            "name": nominee.name,
            "relationship": nominee.relationship,
            "sharePct": nominee.share_pct,
        }
        if nominee
        else None,
        issued_on=today,
    )
    session.add(policy)
    session.flush()  # proposal_id UNIQUE: a second issue for this proposal fails here
    for member in proposal.members:
        session.add(
            PolicyMember(
                policy_id=policy.id,
                relation=member.relation,
                full_name=member.full_name,
                dob=date.fromisoformat(member.dob),
            )
        )
    write_audit(
        session,
        actor_id=user.id,
        actor_role=user.role,
        action="policy.issued",
        entity="policy",
        entity_id=policy.policy_no,
        details={"proposalId": str(proposal.proposal_id), "wordingVersion": wording},
    )
    queue_email(
        session,
        user_id=user.id,
        subject=f"Your policy {policy.policy_no} is issued",
        body=(
            f"Your policy {policy.policy_no} covers you from {rules.show_date(policy.start_date)} "
            f"to {rules.show_date(policy.end_date)}. Free-look ends on "
            f"{rules.show_date(policy.free_look_end)}."
        ),
    )
    return policy


# The customer's policy by number, or 404 (never 403 for someone else's).
def own_policy(session: Session, user: CurrentUser, policy_no: str, lock: bool = False) -> Policy:
    """Return the caller's policy."""
    query = select(Policy).where(Policy.policy_no == policy_no, Policy.customer_id == user.id)
    policy = session.scalar(query.with_for_update() if lock else query)
    if policy is None:
        raise AppError("NOT_FOUND", "That policy was not found.", 404)
    return policy


# POST /api/policies/{no}/cancel: free-look only, guarded ISSUED -> CANCELLED.
def cancel(session: Session, user: CurrentUser, policy_no: str, reason: str | None) -> CancelOut:
    """Cancel within free-look and record the refund."""
    policy = own_policy(session, user, policy_no, lock=True)
    today = clock.today()
    if policy.state != "ISSUED":
        raise AppError("INVALID_STATE", "This policy is already cancelled.", 409)
    if today > policy.free_look_end:
        raise AppError("FREE_LOOK_OVER", "The free-look period has ended for this policy.", 409)
    has_claim = policy_has_claims(session, policy.id)
    result = rules.refund(policy.premium_paid_inr, policy.start_date, today, has_claim)
    moved = session.execute(
        update(Policy)
        .where(Policy.id == policy.id, Policy.state == "ISSUED")
        .values(state="CANCELLED")
    ).rowcount
    if moved == 0:
        raise AppError("INVALID_STATE", "This policy is already cancelled.", 409)
    session.add(
        Cancellation(
            policy_id=policy.id,
            cancelled_on=today,
            days_in_force=result.days_in_force,
            risk_premium_inr=result.risk_premium,
            refund_inr=result.refund,
            reason=reason,
        )
    )
    write_audit(
        session,
        actor_id=user.id,
        actor_role=user.role,
        action="policy.cancelled",
        entity="policy",
        entity_id=policy.policy_no,
        details={"refund": result.refund, "daysInForce": result.days_in_force},
    )
    return CancelOut(
        policy_no=policy.policy_no,
        status="CANCELLED",
        cancelled_on=today,
        days_in_force=result.days_in_force,
        premium_paid=policy.premium_paid_inr,
        risk_premium=result.risk_premium,
        refund=result.refund,
        refund_reason=result.reason,
    )


# POST /api/policies/{no}/renewal-quote: same plan and cover, ages at the renewal start.
def renewal_quote(session: Session, user: CurrentUser, policy_no: str) -> RenewalQuoteOut:
    """Create a quote for renewing the policy."""
    policy = own_policy(session, user, policy_no)
    today = clock.today()
    status = rules.policy_status(policy.state, policy.start_date, policy.end_date, today)
    if not rules.renewal_info(policy.end_date, status, today).renew_now_available:
        raise AppError("RENEWAL_NOT_OPEN", "Renewal opens 60 days before the end date.", 409)
    renewal_start = rules.term_dates(today, policy.end_date).start
    members = session.scalars(select(PolicyMember).where(PolicyMember.policy_id == policy.id))
    ages = [MemberAge(m.relation, rules.age_on(m.dob, renewal_start)) for m in members]
    quote = create_quote(session, user.id, policy.plan_id, policy.sum_insured, ages, [])
    return RenewalQuoteOut(
        policy_no=policy.policy_no,
        quote_ref=quote.quote_ref,
        total_payable=quote.breakdown.total,
        valid_till=quote.valid_till,
    )
