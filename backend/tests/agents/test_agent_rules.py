"""Pure agent rules: authority, confidence, labels, reminder window, missing documents."""

from decimal import Decimal

from app.agents import rules


# 1,00,000 is the officer's limit; one rupee more needs a senior manager.
def test_authority_follows_the_one_lakh_rule():
    assert rules.required_authority("PAY", 100000, 100000) == "CLAIMS_OFFICER"
    assert rules.required_authority("PAY", 100001, 100001) == "SENIOR_CLAIMS_MANAGER"


# A rejection is judged on the billed amount, not on the payable zero.
def test_rejection_authority_uses_the_billed_amount():
    assert rules.required_authority("REJECT", 0, 340000) == "SENIOR_CLAIMS_MANAGER"
    assert rules.required_authority("REJECT", 0, 60000) == "CLAIMS_OFFICER"


# Engine proposals map to the three labels the agents use.
def test_proposal_labels():
    assert rules.proposal_label("APPROVE_FULL") == "PAY"
    assert rules.proposal_label("APPROVE_PARTIAL") == "PAY"
    assert rules.proposal_label("REJECT") == "REJECT"
    assert rules.proposal_label("REFER_MEDICAL_REVIEW") == "REFER_MEDICAL_REVIEW"


# Confidence comes from code: refer 0.74, waiting-period reject 0.88, everything else 0.92.
def test_confidence_rules():
    assert rules.confidence("REFER_MEDICAL_REVIEW", []) == Decimal("0.74")
    waiting = ["PED_WAITING_PERIOD: day 399 of 1095 under wording 2025.2"]
    assert rules.confidence("REJECT", waiting) == Decimal("0.88")
    assert rules.confidence("REJECT", ["INITIAL_WAITING_PERIOD: day 4 of 30"]) == Decimal("0.88")
    assert rules.confidence("REJECT", ["POLICY_CANCELLED"]) == Decimal("0.92")
    assert rules.confidence("PAY", ["NON_PAYABLE_CONSUMABLES: INR 12500 deducted"]) == Decimal(
        "0.92"
    )


# Reminders go out only from 30 days before expiry up to the expiry day, and not if renewed.
def test_reminder_window():
    assert rules.should_remind(30, renewed=False)
    assert rules.should_remind(0, renewed=False)
    assert not rules.should_remind(31, renewed=False)
    assert not rules.should_remind(-1, renewed=False)
    assert not rules.should_remind(10, renewed=True)


# Only documents that are due now count as missing; "due after discharge" is not missing yet.
def test_missing_documents_are_the_due_ones():
    statuses = [
        ("HEALTH_CARD_OR_ID", "RECEIVED"),
        ("DISCHARGE_SUMMARY", "DUE"),
        ("FINAL_BILL", "DUE_AFTER_DISCHARGE"),
    ]
    assert rules.missing_documents(statuses) == ["DISCHARGE_SUMMARY"]


# A senior manager can decide what an officer can; an officer cannot decide senior cases.
def test_can_approve_by_role():
    assert rules.can_approve("SENIOR_CLAIMS_MANAGER", "CLAIMS_OFFICER")
    assert rules.can_approve("SENIOR_CLAIMS_MANAGER", "SENIOR_CLAIMS_MANAGER")
    assert rules.can_approve("CLAIMS_OFFICER", "CLAIMS_OFFICER")
    assert not rules.can_approve("CLAIMS_OFFICER", "SENIOR_CLAIMS_MANAGER")
    assert not rules.can_approve("ADMIN", "CLAIMS_OFFICER")
