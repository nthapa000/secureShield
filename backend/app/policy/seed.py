"""Seed the demo policies from data/seed/policies.yaml (called by scripts/seed.py)."""

from datetime import date, timedelta
from pathlib import Path
from uuid import UUID

import yaml
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.policy import rules
from app.policy.models import Policy, PolicyMember
from app.pricing.public import MemberAge, price


# Insert each policy once; the premium comes from the engine for ages at the term start.
def seed(session: Session) -> None:
    """Load this module's seed rows (safe to run again)."""
    path = Path(get_settings().data_dir) / "seed" / "policies.yaml"
    for row in yaml.safe_load(path.read_text(encoding="utf-8"))["policies"]:
        if session.scalar(select(Policy.id).where(Policy.policy_no == row["policy_no"])):
            continue
        start = date.fromisoformat(str(row["start_date"]))
        issued_on = date.fromisoformat(str(row["issued_on"]))
        members = row["members"]
        ages = [
            MemberAge(m["relation"], rules.age_on(date.fromisoformat(str(m["dob"])), start))
            for m in members
        ]
        premium = price(session, row["plan_id"], row["cover"], ages, []).total
        nominee = row["nominee"]
        policy = Policy(
            policy_no=row["policy_no"],
            proposal_id=None,
            customer_id=UUID(row["customer_id"]),
            plan_id=row["plan_id"],
            sum_insured=row["cover"],
            start_date=start,
            end_date=rules.add_years(start, 1) - timedelta(days=1),
            cover_since=date.fromisoformat(str(row["cover_since"])),
            free_look_end=rules.term_dates(issued_on).free_look_end,
            premium_paid_inr=premium,
            state="ISSUED",
            wording_version=row["wording_version"],
            renewal_of_policy_no=row["renewal_of_policy_no"],
            nominee={
                "name": nominee["name"],
                "relationship": nominee["relationship"],
                "sharePct": nominee["share_pct"],
            },
            issued_on=issued_on,
        )
        session.add(policy)
        session.flush()
        for member in members:
            session.add(
                PolicyMember(
                    policy_id=policy.id,
                    relation=member["relation"],
                    full_name=member["full_name"],
                    dob=date.fromisoformat(str(member["dob"])),
                )
            )
