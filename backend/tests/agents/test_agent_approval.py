"""Approval queue: authority by role, one decision per proposal, the person's id is recorded."""

from uuid import uuid4

import pytest

from app.agents import orchestrator, service
from app.agents.fakes import StaticSource
from app.shared.auth import CurrentUser
from app.shared.errors import AppError


def person(role):
    return CurrentUser(id=uuid4(), role=role, email=f"{role.lower()}@secureshield.example")


# Run the golden claim (112,500 needs a senior manager) and return source and the proposal row.
def proposal(session):
    source = StaticSource.golden_0388()
    run = orchestrator.run(session, source, goal="claim.event", subject="CL-26-0388")
    return source, service.actions_of(session, run.id)[-1]


# An officer cannot decide a proposal above his limit: 403 and nothing is applied.
def test_officer_cannot_approve_above_the_limit(session):
    source, action = proposal(session)
    with pytest.raises(AppError) as caught:
        service.decide(session, source, action.id, "approve", person("CLAIMS_OFFICER"))
    assert caught.value.status == 403 and source.applied == []
    assert action.status == "proposed"


# A senior manager approves: status, person and time are stored and the claim decision applied.
def test_senior_manager_approves_and_it_is_applied_once(session):
    source, action = proposal(session)
    manager = person("SENIOR_CLAIMS_MANAGER")
    done = service.decide(session, source, action.id, "approve", manager)
    assert done.status == "approved" and done.approver_id == manager.id and done.decided_at
    assert source.applied == [("CL-26-0388", "PAY", 112500, manager.id)]
    with pytest.raises(AppError) as caught:
        service.decide(session, source, action.id, "approve", manager)
    assert caught.value.status == 409 and len(source.applied) == 1


# Rejecting a proposal changes the status but applies nothing to the claim.
def test_rejecting_a_proposal_applies_nothing(session):
    source, action = proposal(session)
    done = service.decide(session, source, action.id, "reject", person("SENIOR_CLAIMS_MANAGER"))
    assert done.status == "rejected" and source.applied == []


# Only proposals can be decided; a blocked or executed row gives 409.
def test_only_proposed_rows_can_be_decided(session):
    source = StaticSource.golden_0388()
    run = orchestrator.run(
        session, source, goal="attempt:ELIGIBILITY:approve_claim", subject="CL-26-0388"
    )
    blocked = service.actions_of(session, run.id)[0]
    with pytest.raises(AppError) as caught:
        service.decide(session, source, blocked.id, "approve", person("SENIOR_CLAIMS_MANAGER"))
    assert caught.value.status == 409
