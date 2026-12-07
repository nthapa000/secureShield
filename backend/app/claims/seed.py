"""Seed demo claims (called by scripts/seed.py); eligibility is computed by the rules, not typed."""

from datetime import date

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.claims import rules, service
from app.claims.models import Claim, ClaimDocument
from app.policy.public import get_policy_context

LAST_SEEDED_NUMBER = 390  # live claims start at CL-26-0391

# Synthetic claims: the brief's CL-26-0388 plus two more for the staff queue.
DEMO_CLAIMS = [
    {
        "claim_no": "CL-26-0388",
        "policy_no": "POL-HF-25-001207",  # Neha Kulkarni, Care Plus
        "member_name": "Neha Kulkarni",
        "hospital_name": "Sunrise Care Hospital, Pune",
        "cause": "ILLNESS",
        "related": False,
        "admission_date": date(2026, 11, 24),
        "mode": "CASHLESS",
        "estimate": 125000,
        "room_charges": 30000,
        "room_days": 5,
        "consumables": 12500,
    },
    {
        "claim_no": "CL-26-0389",
        "policy_no": "POL-HF-25-003108",  # Priya Nair, Family Shield 2025.2, knee declared
        "member_name": "Priya Nair",
        "hospital_name": "Lakeview Hospital, Pune",
        "cause": "ILLNESS",
        "related": True,
        "admission_date": date(2026, 11, 25),
        "mode": "CASHLESS",
        "estimate": 180000,
        "room_charges": 40000,
        "room_days": 4,
        "consumables": 9000,
    },
    {
        "claim_no": "CL-26-0390",
        "policy_no": "POL-HF-25-001207",
        "member_name": "Neha Kulkarni",
        "hospital_name": "Baner Medical Centre, Pune",
        "cause": "ACCIDENT",
        "related": False,
        "admission_date": date(2026, 11, 20),
        "mode": "CASHLESS",
        "estimate": 42000,
        "room_charges": 10000,
        "room_days": 2,
        "consumables": 2000,
    },
]


# Insert one claim with its pre-discharge documents received, then run the rules.
def seed_claim(session: Session, row: dict) -> None:
    """Add the claim unless its policy is missing."""
    context = get_policy_context(session, row["policy_no"])
    if context is None:
        return
    claim = Claim(
        claim_no=row["claim_no"],
        policy_id=context.policy_id,
        policy_no=context.policy_no,
        customer_id=context.customer_id,
        plan_id=context.plan_id,
        member_name=row["member_name"],
        hospital_name=row["hospital_name"],
        cause=row["cause"],
        related_to_declared_condition=row["related"],
        admission_date=row["admission_date"],
        mode=row["mode"],
        estimate_inr=row["estimate"],
        room_charges_inr=row["room_charges"],
        room_days=row["room_days"],
        consumables_inr=row["consumables"],
        other_charges_inr=row["estimate"] - row["room_charges"] - row["consumables"],
        regional_median_inr=rules.DEFAULT_REGIONAL_MEDIAN_INR,
        status="INTIMATED",
        intimated_on=row["admission_date"],
    )
    session.add(claim)
    session.flush()
    for doc_type, status in rules.required_documents(row["mode"]):
        received = status == "DUE"
        session.add(
            ClaimDocument(
                claim_id=claim.id,
                doc_type=doc_type,
                status="RECEIVED" if received else status,
                file_name=f"{doc_type.lower()}.pdf" if received else None,
            )
        )
    session.flush()
    service.run_eligibility(session, claim)


# Insert each demo claim once and move the number sequence past them (safe to run again).
def seed(session: Session) -> None:
    """Load this module's seed rows."""
    for row in DEMO_CLAIMS:
        if service.find_claim(session, row["claim_no"]) is None:
            seed_claim(session, row)
    session.execute(
        text(
            "SELECT setval('claim_no_seq', GREATEST(:last, (SELECT last_value FROM claim_no_seq)))"
        ),
        {"last": LAST_SEEDED_NUMBER},
    )
