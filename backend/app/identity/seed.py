"""Seed identity: demo accounts (data/seed/identity.yaml) and PIN ranges (dataset cities)."""

import csv
from datetime import date
from pathlib import Path
from uuid import UUID

import yaml
from sqlalchemy.orm import Session

from app.config import get_settings
from app.identity import service
from app.identity.models import CustomerProfile, PinRange, User
from app.shared import clock
from app.shared.masking import mask_pan


# Load PIN ranges from the dataset's cities.csv.
def seed_pin_ranges(session: Session) -> None:
    """Insert one row per city."""
    path = Path(get_settings().data_dir) / "dataset" / "reference" / "cities.csv"
    with path.open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            session.add(
                PinRange(city=row["city"], pin_from=int(row["pin_from"]), pin_to=int(row["pin_to"]))
            )


# Insert one demo account, with a customer profile when it has a PAN.
def seed_account(session: Session, row: dict, password: str) -> None:
    """Create a user (and profile) from a YAML row."""
    user = User(
        id=UUID(row["id"]),
        email=row["email"],
        mobile=row.get("mobile"),
        password_hash=service.hash_password(password),
        role=row["role"],
    )
    session.add(user)
    session.flush()
    if "pan" not in row:
        return
    now = clock.now()
    session.add(
        CustomerProfile(
            user_id=user.id,
            full_name=row["full_name"],
            dob=date.fromisoformat(str(row["dob"])),
            pan_encrypted=service.encrypt_pan(row["pan"]),
            pan_masked=mask_pan(row["pan"]),
            pan_hash=service.pan_hash(row["pan"]),
            pin_code=str(row["pin_code"]),
            city=service.city_for(session, str(row["pin_code"])),
            kyc_status=row["kyc_status"],
            mobile_verified=row["mobile_verified"],
            consent_terms_at=now,
            consent_kyc_at=now,
            renewal_reminders=row.get("renewal_reminders", False),
        )
    )


# Seed once; running again does nothing.
def seed(session: Session) -> None:
    """Load PIN ranges and the demo accounts."""
    if session.get(User, UUID("00000000-0000-4000-8000-000000000001")) is not None:
        return
    seed_pin_ranges(session)
    path = Path(get_settings().data_dir) / "seed" / "identity.yaml"
    config = yaml.safe_load(path.read_text(encoding="utf-8"))
    for row in config["accounts"]:
        seed_account(session, row, config["demo_password"])
