"""Pure agent rules: authority, confidence, labels, reminder window. No database, no network."""

from decimal import Decimal

OFFICER_LIMIT_INR = 100_000  # claims officers decide up to this amount (brief section 3.12)
REMINDER_WINDOW_DAYS = 30  # renewal reminders start this many days before expiry
CONFIDENCE_REFER = Decimal("0.74")  # unusual bill: a person must look at it
CONFIDENCE_WAITING_REJECT = Decimal("0.88")  # rejection because of a waiting period
CONFIDENCE_DEFAULT = Decimal("0.92")  # all other rules are certain
ROLE_RANK = {"CLAIMS_OFFICER": 1, "SENIOR_CLAIMS_MANAGER": 2}


# Which role must decide: officer up to 1,00,000, else senior manager (billed amount for a reject).
def required_authority(proposal: str, payable: int, billed: int) -> str:
    """Return the role that must approve the proposal."""
    amount = billed if proposal == "REJECT" else payable
    return "CLAIMS_OFFICER" if amount <= OFFICER_LIMIT_INR else "SENIOR_CLAIMS_MANAGER"


# The reference engine says APPROVE_FULL or APPROVE_PARTIAL; agents say PAY.
def proposal_label(engine_proposal: str) -> str:
    """Map an engine proposal to PAY, REJECT or REFER_MEDICAL_REVIEW."""
    return "PAY" if engine_proposal.startswith("APPROVE") else engine_proposal


# Confidence is computed from the rules that fired, never taken from the model.
def confidence(proposal: str, reasons: list[str]) -> Decimal:
    """Return 0.74 for a referral, 0.88 for a waiting-period rejection, else 0.92."""
    if proposal == "REFER_MEDICAL_REVIEW":
        return CONFIDENCE_REFER
    if proposal == "REJECT" and any("WAITING_PERIOD" in reason for reason in reasons):
        return CONFIDENCE_WAITING_REJECT
    return CONFIDENCE_DEFAULT


# Remind from 30 days before expiry to the expiry day, unless already renewed.
def should_remind(days_to_renewal: int, renewed: bool) -> bool:
    """Return True when a renewal reminder is due."""
    return not renewed and 0 <= days_to_renewal <= REMINDER_WINDOW_DAYS


# Documents due now; "due after discharge" is not missing yet.
def missing_documents(statuses: list[tuple[str, str]]) -> list[str]:
    """Return the document types whose status is DUE."""
    return [doc_type for doc_type, status in statuses if status == "DUE"]


# A senior manager can decide what an officer can; nobody else can decide.
def can_approve(user_role: str, required_role: str) -> bool:
    """Return True when the user's role meets the proposal's required role."""
    return ROLE_RANK.get(user_role, 0) >= ROLE_RANK[required_role]
