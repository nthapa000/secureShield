"""Pure business rules for the claims module: no database, no network.

Eligibility is a small port of eligibility() in data/dataset/generator/engine.py (MAIN_PLAN 12.6).
It only proposes; a person decides.
"""

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal

from app.shared.money import round_half_up

OFFICER_LIMIT_INR = 100_000  # claims officers decide up to this amount (brief 3.12)
INITIAL_WAIT_DAYS = 30  # illness only; accidents are exempt (every plan's wording)
UNUSUAL_BILL_RATIO = Decimal("2.5")  # bill / regional median at or above: medical review
DEFAULT_REGIONAL_MEDIAN_INR = 80_000  # synthetic Pune median for one admission (POC value)

PLAN_NAMES = {
    "OI-CB": "Care Basic",
    "OI-CP": "Care Plus",
    "BG-FS": "Family Shield",
    "HL-PH": "Premier Health",
}

# Plan facts the eligibility check needs (engine.py PLANS); only Premier Health pays consumables.
CONSUMABLES_PAYABLE = {"HL-PH"}
ROOM_RENT_CAP_PER_DAY = {"OI-CB": 5000}
COPAY_PCT = {"OI-CB": 10}

# Declared-condition (PED) wait in months by plan and wording version (engine.py WORDINGS).
PED_WAIT_MONTHS = {
    ("BG-FS", "2025.2"): 36,
    ("BG-FS", "2026.1"): 24,
    ("OI-CP", "2025.1"): 36,
    ("OI-CB", "2025.1"): 36,
    ("HL-PH", "2025.1"): 12,
}
DEFAULT_PED_WAIT_MONTHS = 36  # strictest wording when a version is unknown

# Documents due when a claim is raised (MAIN_PLAN 9.2).
PRE_DISCHARGE_DOCS = ["ID_OR_HEALTH_CARD", "DOCTOR_ADVICE", "COST_ESTIMATE"]
TRACKER_STEPS = ["INTIMATED", "DOCUMENTS_COMPLETE", "ELIGIBILITY_CHECK", "DECISION"]


@dataclass
class ClaimInput:
    """The facts of one claim and its policy that the rules look at."""

    plan_id: str
    wording_version: str
    cover: int
    cover_since: date
    start_date: date
    end_date: date
    cancelled: bool
    admission_date: date
    cause: str
    related_to_declared_condition: bool
    room_charges: int
    room_days: int
    consumables: int
    other_charges: int
    regional_median: int


@dataclass
class Eligibility:
    """The rules' proposal: APPROVE_FULL, APPROVE_PARTIAL, REJECT or REFER_MEDICAL_REVIEW."""

    proposal: str
    payable: int
    billed: int
    required_authority: str
    reasons: list[str] = field(default_factory=list)

    @property
    def eligible(self) -> bool:
        """A rejected claim is not eligible; every other proposal is."""
        return self.proposal != "REJECT"


# Same month-to-day rule as the reference engine: 12 months = 365 days, other months 30.
def months_to_days(months: int) -> int:
    """Return the waiting period in days."""
    return months // 12 * 365 + (months % 12) * 30


# Who may decide an amount.
def required_authority(amount: int) -> str:
    """Return CLAIMS_OFFICER up to the officer limit, else SENIOR_CLAIMS_MANAGER."""
    return "CLAIMS_OFFICER" if amount <= OFFICER_LIMIT_INR else "SENIOR_CLAIMS_MANAGER"


# Reasons the claim cannot be paid at all: not in force or still in a waiting period.
def blocking_reasons(claim: ClaimInput) -> list[str]:
    """Return the rejection reasons (empty when the claim may be paid)."""
    if claim.cancelled:
        return ["POLICY_CANCELLED: the policy was cancelled"]
    if not claim.start_date <= claim.admission_date <= claim.end_date:
        return ["POLICY_NOT_IN_FORCE: the policy did not cover the admission date"]
    reasons = []
    day = (claim.admission_date - claim.cover_since).days
    if claim.cause == "ILLNESS" and day < INITIAL_WAIT_DAYS:
        reasons.append(f"INITIAL_WAITING_PERIOD: day {day} of {INITIAL_WAIT_DAYS} (illness)")
    if claim.related_to_declared_condition:
        key = (claim.plan_id, claim.wording_version)
        wait_days = months_to_days(PED_WAIT_MONTHS.get(key, DEFAULT_PED_WAIT_MONTHS))
        if day < wait_days:
            reasons.append(
                f"PED_WAITING_PERIOD: day {day} of {wait_days} "
                f"under wording {claim.wording_version}"
            )
    return reasons


# Amounts the plan does not pay: consumables and room rent above the daily cap.
def deductions(claim: ClaimInput) -> tuple[int, list[str]]:
    """Return the non-payable total and the reasons."""
    non_payable = 0
    reasons = []
    if claim.plan_id not in CONSUMABLES_PAYABLE and claim.consumables:
        non_payable += claim.consumables
        reasons.append(
            f"NON_PAYABLE_CONSUMABLES: consumables not payable, INR {claim.consumables} deducted"
        )
    cap = ROOM_RENT_CAP_PER_DAY.get(claim.plan_id)
    if cap and claim.room_days and claim.room_charges > cap * claim.room_days:
        excess = claim.room_charges - cap * claim.room_days
        non_payable += excess
        reasons.append(f"ROOM_RENT_CAP: INR {excess} above INR {cap}/day deducted")
    return non_payable, reasons


# The whole check (MAIN_PLAN 12.6): block, deduct, co-pay, cap at cover, flag unusual bills.
def check_eligibility(claim: ClaimInput) -> Eligibility:
    """Return the proposal, payable amount, reasons and the authority needed."""
    billed = claim.room_charges + claim.consumables + claim.other_charges
    reasons = blocking_reasons(claim)
    if reasons:
        return Eligibility("REJECT", 0, billed, required_authority(billed), reasons)
    non_payable, reasons = deductions(claim)
    admissible = billed - non_payable
    copay_pct = COPAY_PCT.get(claim.plan_id, 0)
    copay = round_half_up(Decimal(admissible) * copay_pct / 100)
    if copay:
        reasons.append(f"COPAY_{copay_pct}PCT: INR {copay}")
    payable = admissible - copay
    if payable > claim.cover:
        reasons.append(f"SUM_INSURED_CAP: payable limited to INR {claim.cover}")
        payable = claim.cover
    ratio = Decimal(billed) / Decimal(claim.regional_median)
    if ratio >= UNUSUAL_BILL_RATIO:
        reasons.append(
            f"UNUSUAL_BILL: {ratio.quantize(Decimal('0.01'))}x the regional median "
            f"of INR {claim.regional_median}"
        )
        return Eligibility(
            "REFER_MEDICAL_REVIEW", payable, billed, required_authority(payable), reasons
        )
    proposal = "APPROVE_FULL" if payable == billed else "APPROVE_PARTIAL"
    return Eligibility(proposal, payable, billed, required_authority(payable), reasons)


# Documents for a new claim; reimbursement also needs the final bill and discharge summary now.
def required_documents(mode: str) -> list[tuple[str, str]]:
    """Return (doc_type, status) pairs for a new claim."""
    docs = [(doc_type, "DUE") for doc_type in PRE_DISCHARGE_DOCS]
    if mode == "REIMBURSEMENT":
        return docs + [("FINAL_BILL", "DUE"), ("DISCHARGE_SUMMARY", "DUE")]
    return docs + [("DISCHARGE_SUMMARY", "DUE_AFTER_DISCHARGE")]


# The eligibility check runs once every document that is due now has arrived.
def documents_complete(statuses: list[str]) -> bool:
    """Return True when no document is still DUE."""
    return "DUE" not in statuses


# Who may record a decision: officers only up to their limit and on officer-level claims.
def within_authority(role: str, amount: int, claim_authority: str | None) -> bool:
    """Return True when the role may decide this amount on this claim."""
    if role == "SENIOR_CLAIMS_MANAGER":
        return True
    if role != "CLAIMS_OFFICER":
        return False
    return amount <= OFFICER_LIMIT_INR and claim_authority != "SENIOR_CLAIMS_MANAGER"
