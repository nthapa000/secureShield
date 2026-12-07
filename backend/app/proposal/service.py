"""Proposal database work (MAIN_PLAN 12.2, TRACK_B 5.2): checks, underwriting, storage."""

from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.identity.public import get_customer
from app.platform.public import write_audit
from app.pricing.public import MemberAge, NotRated, get_quote, price
from app.proposal import rules
from app.proposal.models import Proposal, ProposalMember
from app.proposal.schemas import ProposalOut, ProposalRequest
from app.shared import clock
from app.shared.auth import CurrentUser
from app.shared.errors import AppError


# Turn the request members into rule inputs.
def applicants(body: ProposalRequest) -> list[rules.Applicant]:
    """Return one Applicant per member."""
    people = []
    for member in body.members:
        condition = None
        if member.condition is not None:
            condition = rules.Condition(member.condition.code, member.condition.since_year)
        people.append(rules.Applicant(member.relation, member.full_name, member.dob, condition))
    return people


# The customer's own quote that is still valid (404 for someone else's, 409 when expired).
def load_quote(session: Session, user: CurrentUser, quote_ref: str):
    """Return the quote snapshot after the ownership and expiry checks."""
    quote = get_quote(session, quote_ref, user.id)
    if quote is None:
        raise AppError("NOT_FOUND", "That quote was not found.", 404)
    if quote.valid_till < clock.today():
        raise AppError("QUOTE_EXPIRED", "This quote has expired. Please get a new quote.", 409)
    return quote


# Members must be the same people (relations) the quote was priced for.
def check_members_match(body: ProposalRequest, quote) -> None:
    """Raise 422 when the relations differ from the quote."""
    # Son and daughter price the same, so only the adult/child shape must match.
    def shape(relations: list[str]) -> list[str]:
        return sorted(r if r in rules.ADULT_RELATIONS else "child" for r in relations)

    wanted = shape([member.relation for member in quote.members])
    given = shape([member.relation for member in body.members])
    if wanted != given:
        raise AppError("VALIDATION_ERROR", "Members must match the people on the quote.", 422)


# Re-price with ages from dob; a different total means the customer must see the new price.
def reprice(session: Session, body: ProposalRequest, quote) -> int:
    """Return the total; raise 409 PRICE_CHANGED with the new numbers when it moved."""
    today = clock.today()
    members = [MemberAge(m.relation, rules.age_on(m.dob, today)) for m in body.members]
    try:
        breakdown = price(session, quote.plan_id, quote.cover, members, quote.addons)
    except NotRated as error:
        raise AppError("NOT_RATED", error.reason, 422) from None
    if breakdown.total != quote.breakdown.total:
        details = {"newTotal": breakdown.total, "oldTotal": quote.breakdown.total}
        raise AppError(
            "PRICE_CHANGED", "The ages on the form change the price. Please review.", 409, details
        )
    return breakdown.total


# POST /api/proposals: KYC, quote, members, underwriting, price, store, audit.
def submit(session: Session, user: CurrentUser, body: ProposalRequest) -> ProposalOut:
    """Create a proposal and return the underwriting result."""
    if get_customer(session, user.id).kyc_status != "VERIFIED":
        raise AppError("KYC_NOT_VERIFIED", "Please complete KYC before submitting.", 409)
    quote = load_quote(session, user, body.quote_ref)
    check_members_match(body, quote)
    people = applicants(body)
    result = rules.underwrite(people, quote.cover, clock.today())
    # A declined proposal is stored with the quote price: it can never be paid anyway.
    total = quote.breakdown.total if result.status == "DECLINED" else reprice(session, body, quote)
    proposal = store(session, user, body, quote, result, total)
    write_audit(
        session,
        actor_id=user.id,
        actor_role=user.role,
        action=f"proposal.{result.status.lower()}",
        entity="proposal",
        entity_id=str(proposal.id),
        details={"quoteRef": quote.quote_ref, "rulesVersion": rules.RULES_VERSION},
    )
    return to_out(proposal)


# Insert the proposal and its members in the request transaction.
def store(session: Session, user: CurrentUser, body, quote, result, total: int) -> Proposal:
    """Save the proposal rows and return the proposal."""
    now = clock.now()
    proposal = Proposal(
        quote_ref=quote.quote_ref,
        customer_id=user.id,
        status=result.status,
        reasons=[
            {"rule": o.rule, "member": o.member, "message": o.message} for o in result.reasons
        ],
        checks=[{"rule": o.rule, "passed": o.passed, "message": o.message} for o in result.checks],
        rules_version=rules.RULES_VERSION,
        plan_id=quote.plan_id,
        sum_insured=quote.cover,
        total_inr=total,
        nominee_name=body.nominee.name,
        nominee_relationship=body.nominee.relationship,
        nominee_share_pct=body.nominee.share_pct,
        address=body.address.model_dump(by_alias=True),
        info_true_at=now,
        wording_read_at=now,
        renewal_of_policy_no=body.renewal_of_policy_no,
    )
    session.add(proposal)
    session.flush()
    for member in body.members:
        outcomes = [o for o in result.reasons if o.member == member.full_name]
        condition = member.condition
        session.add(
            ProposalMember(
                proposal_id=proposal.id,
                relation=member.relation,
                full_name=member.full_name,
                dob=member.dob,
                condition_code=condition.code if condition else None,
                condition_details=condition.details if condition else None,
                condition_since_year=condition.since_year if condition else None,
                result=rules.combine(outcomes),
                reason="; ".join(o.message for o in outcomes) or None,
            )
        )
    return proposal


# Proposal row to the API shape.
def to_out(proposal: Proposal) -> ProposalOut:
    """Return the response model for a proposal."""
    return ProposalOut(
        proposal_id=proposal.id,
        status=proposal.status,
        reasons=proposal.reasons,
        checks=proposal.checks,
        can_pay=proposal.status == "ACCEPTED",
        total_payable=proposal.total_inr,
        quote_ref=proposal.quote_ref,
        plan_id=proposal.plan_id,
        cover_amount=proposal.sum_insured,
    )


# GET /api/proposals/{id}: the owner's proposal or 404.
def get_own(session: Session, user: CurrentUser, proposal_id: UUID) -> ProposalOut:
    """Return the caller's proposal."""
    proposal = session.scalar(
        select(Proposal).where(Proposal.id == proposal_id, Proposal.customer_id == user.id)
    )
    if proposal is None:
        raise AppError("NOT_FOUND", "That proposal was not found.", 404)
    return to_out(proposal)


# COULD: the referred proposals waiting for an underwriter, oldest first.
def list_referred(session: Session) -> list[ProposalOut]:
    """Return every REFERRED proposal."""
    query = select(Proposal).where(Proposal.status == "REFERRED").order_by(Proposal.created_at)
    return [to_out(p) for p in session.scalars(query)]


# COULD: guarded move REFERRED -> ACCEPTED or DECLINED (409 when the state moved on).
def decide(session: Session, user: CurrentUser, proposal_id: UUID, decision: str, note: str):
    """Apply an underwriter decision and audit it."""
    if decision not in rules.ALLOWED_MOVES["REFERRED"]:
        raise AppError("INVALID_STATE", "That decision is not allowed.", 409)
    moved = session.execute(
        update(Proposal)
        .where(Proposal.id == proposal_id, Proposal.status == "REFERRED")
        .values(status=decision)
    ).rowcount
    if moved == 0:
        raise AppError("INVALID_STATE", "This proposal is not waiting for a decision.", 409)
    write_audit(
        session,
        actor_id=user.id,
        actor_role=user.role,
        action=f"proposal.underwriter_{decision.lower()}",
        entity="proposal",
        entity_id=str(proposal_id),
        details={"note": note},
    )
    return {"proposalId": str(proposal_id), "status": decision}
