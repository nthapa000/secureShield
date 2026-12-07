"""Read side of the policy module: My policies list and detail (MAIN_PLAN 9.2, 12.4)."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.policy import rules
from app.policy.models import Policy, PolicyMember
from app.policy.schemas import MemberOut, PolicyOut, RenewalOut
from app.pricing.public import get_plan
from app.shared import clock
from app.shared.auth import CurrentUser


# One policy row to the API shape, with status, label and renewal computed for today.
def to_out(session: Session, policy: Policy) -> PolicyOut:
    """Return the customer view of a policy."""
    today = clock.today()
    status = rules.policy_status(policy.state, policy.start_date, policy.end_date, today)
    renewal = rules.renewal_info(policy.end_date, status, today)
    plan = get_plan(session, policy.plan_id)
    members = session.scalars(
        select(PolicyMember)
        .where(PolicyMember.policy_id == policy.id)
        .order_by(PolicyMember.full_name)
    )
    return PolicyOut(
        policy_no=policy.policy_no,
        plan_id=policy.plan_id,
        plan_name=plan.plan_name if plan else policy.plan_id,
        insurer=plan.insurer if plan else "",
        cover_amount=policy.sum_insured,
        start_date=policy.start_date,
        end_date=policy.end_date,
        cover_since=policy.cover_since,
        premium_paid=policy.premium_paid_inr,
        members=[MemberOut(relation=m.relation, full_name=m.full_name, dob=m.dob) for m in members],
        status=status,
        status_label=rules.status_label(status, policy.start_date, policy.end_date),
        free_look_end=policy.free_look_end,
        can_cancel=policy.state == "ISSUED" and today <= policy.free_look_end,
        wording_version=policy.wording_version,
        renewal=RenewalOut(**vars(renewal)),
        nominee=policy.nominee,
        issued_on=policy.issued_on,
    )


# GET /api/policies: the caller's policies, newest first, one page.
def list_own(session: Session, user: CurrentUser, page: int, size: int) -> dict:
    """Return a page of the caller's policies."""
    where = Policy.customer_id == user.id
    total = session.scalar(select(func.count()).select_from(Policy).where(where)) or 0
    rows = session.scalars(
        select(Policy)
        .where(where)
        .order_by(Policy.start_date.desc(), Policy.policy_no.desc())
        .offset((page - 1) * size)
        .limit(size)
    )
    items = [to_out(session, row).model_dump(by_alias=True, mode="json") for row in rows]
    return {"items": items, "page": page, "size": size, "total": total}
