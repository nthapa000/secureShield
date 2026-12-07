"""Pay once under a real race (MAIN_PLAN 12.3): two threads, committed sessions, 5 runs."""

import threading
from uuid import UUID, uuid4

import pytest
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.platform.models import AuditLog, EmailOutbox
from app.policy import service
from app.policy.models import Payment, Policy, PolicyMember
from app.policy.schemas import PaymentRequest
from app.proposal.models import Proposal, ProposalMember
from app.shared import clock
from app.shared.auth import CurrentUser
from app.shared.errors import AppError

NEHA = CurrentUser(UUID("00000000-0000-4000-8000-000000000001"), "CUSTOMER", "neha@example.com")
RUNS = 5


# A committed accepted proposal (the race needs separate transactions, not the test savepoint).
def committed_proposal(engine) -> UUID:
    with Session(engine) as session:
        now = clock.now()
        proposal = Proposal(
            quote_ref="BG-FS-10L-2026-9999",
            customer_id=NEHA.id,
            status="ACCEPTED",
            reasons=[],
            checks=[],
            rules_version="UW-2026.1",
            plan_id="BG-FS",
            sum_insured=1000000,
            total_inr=23296,
            nominee_name="Aditya Kulkarni",
            nominee_relationship="SPOUSE",
            nominee_share_pct=100,
            address={"line1": "12 Baner Road", "city": "Pune", "pinCode": "411045"},
            info_true_at=now,
            wording_read_at=now,
        )
        session.add(proposal)
        session.flush()
        session.add(
            ProposalMember(
                proposal_id=proposal.id,
                relation="self",
                full_name="Neha Kulkarni",
                dob=clock.today().replace(year=1991, month=3, day=14),
                result="ACCEPTED",
            )
        )
        session.commit()
        return proposal.id


# One "click": its own session and transaction, like one HTTP request.
def click(engine, body: PaymentRequest, key: str, outcomes: list) -> None:
    with Session(engine) as session:
        try:
            outcomes.append(service.pay(session, NEHA, key, body)["status"])
            session.commit()
        except AppError as error:
            session.rollback()
            outcomes.append(error.code)


# Remove everything the run created so other tests see a clean database.
def clean_up(engine, proposal_id: UUID) -> None:
    with Session(engine) as session:
        policy_ids = select(Policy.id).where(Policy.proposal_id == proposal_id)
        session.execute(delete(EmailOutbox).where(EmailOutbox.user_id == NEHA.id))
        session.execute(delete(AuditLog).where(AuditLog.actor_id == NEHA.id))
        session.execute(delete(PolicyMember).where(PolicyMember.policy_id.in_(policy_ids)))
        session.execute(delete(Policy).where(Policy.proposal_id == proposal_id))
        session.execute(delete(Payment).where(Payment.proposal_id == proposal_id))
        session.execute(delete(ProposalMember).where(ProposalMember.proposal_id == proposal_id))
        session.execute(delete(Proposal).where(Proposal.id == proposal_id))
        session.commit()


# Two parallel clicks, same key or two keys: exactly one payment and one policy.
@pytest.mark.parametrize("run", range(RUNS))
@pytest.mark.parametrize("same_key", [True, False])
def test_parallel_double_click_one_payment_one_policy(test_engine, run, same_key):
    proposal_id = committed_proposal(test_engine)
    body = PaymentRequest(proposal_id=proposal_id, method="UPI", upi_id="neha@okbank")
    first_key = str(uuid4())
    keys = [first_key, first_key if same_key else str(uuid4())]
    outcomes: list = []
    threads = [
        threading.Thread(target=click, args=(test_engine, body, key, outcomes)) for key in keys
    ]
    try:
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        with Session(test_engine) as session:
            payments = session.scalar(
                select(func.count()).select_from(Payment).where(Payment.proposal_id == proposal_id)
            )
            policies = session.scalar(
                select(func.count()).select_from(Policy).where(Policy.proposal_id == proposal_id)
            )
        assert (payments, policies) == (1, 1)
        expected = ["SUCCEEDED", "SUCCEEDED"] if same_key else ["ALREADY_PAID", "SUCCEEDED"]
        assert sorted(outcomes) == expected
    finally:
        clean_up(test_engine, proposal_id)
