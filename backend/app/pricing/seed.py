"""Seed pricing from the dataset reference tables (data/dataset/reference, DOC rows only)."""

import csv
from pathlib import Path

from sqlalchemy.orm import Session

from app.config import get_settings
from app.pricing.models import Addon, Insurer, Plan, PricingConfig, RatingBase, RatingFactor

RATING_VERSION = "2026.1"
# Config keys copied from app_config.csv into pricing_config.
CONFIG_KEYS = ("online_discount_pct", "tax_rate_pct", "quote_valid_days")


# Read one reference CSV as a list of dicts.
def read_csv(name: str) -> list[dict]:
    """Load data/dataset/reference/<name>.csv."""
    path = Path(get_settings().data_dir) / "dataset" / "reference" / f"{name}.csv"
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


# Insert catalogue and rating rows; safe to run again (existing keys are skipped).
def seed(session: Session) -> None:
    """Load insurers, plans, base premiums, factors, add-ons and config."""
    if session.get(Insurer, "INS-ORION") is not None:
        return
    for row in read_csv("insurers"):
        session.add(Insurer(id=row["insurer_id"], name=row["name"]))
    session.flush()
    for row in read_csv("plans"):
        session.add(
            Plan(
                id=row["plan_id"],
                insurer_id=row["insurer_id"],
                name=row["name"],
                room_rent=row["room_rent_rule"],
                copay_pct=int(row["copay_pct"]),
                ped_wait_months=int(row["ped_waiting_months_current"]),
                restoration=row["restoration"],
                maternity=row["maternity_cover"],
                maternity_covered=row["maternity_cover"] != "Not covered",
                cashless_hospitals=int(row["cashless_hospitals"]),
                claim_settlement_pct=int(row["claim_settlement_ratio"]),
                popular=row["popular"] == "true",
            )
        )
    session.flush()
    for row in read_csv("rating_base"):
        if row["offered"] == "true":
            session.add(
                RatingBase(
                    plan_id=row["plan_id"],
                    sum_insured=int(row["sum_insured"]),
                    version=RATING_VERSION,
                    base_inr=int(row["base_premium"]),
                )
            )
    for row in read_csv("rating_factors"):
        if row["source"] == "DOC":
            session.add(
                RatingFactor(
                    factor_type=row["factor_type"],
                    key=row["factor_key"],
                    version=RATING_VERSION,
                    value=row["value"],
                    min_age=int(row["min_age"] or 0) if row["min_age"] else None,
                    max_age=int(row["max_age"]) if row["max_age"] else None,
                )
            )
    for row in read_csv("addons"):
        session.add(
            Addon(code=row["addon_code"], name=row["name"], price_inr=int(row["annual_price"]))
        )
    config = {r["config_key"]: r["config_value"] for r in read_csv("app_config")}
    for key in CONFIG_KEYS:
        session.add(PricingConfig(key=key, value=config[key]))
    session.add(PricingConfig(key="rating_version", value=RATING_VERSION))
