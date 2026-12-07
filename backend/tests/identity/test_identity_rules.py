"""Identity rule tests driven by the dataset's registration cases (pure, no database)."""

import csv
import json
from datetime import date
from pathlib import Path

import pytest

from app.config import get_settings
from app.identity.rules import age_on, city_for_pin, password_is_strong, validate_registration

CASES_FILE = Path(get_settings().data_dir) / "dataset/test_cases/registration_cases.csv"
TODAY = date(2026, 11, 25)
CAMEL = {
    "full_name": "fullName",
    "pin_code": "pinCode",
    "consent_terms": "consentTerms",
    "consent_kyc": "consentKyc",
    "confirm_password": "confirmPassword",
}
# Duplicate rows need the dataset's full customer table, so they are tested through the API instead.
ROWS = [
    r for r in csv.DictReader(CASES_FILE.open(encoding="utf-8")) if r["category"] != "DUPLICATE"
]


# Map a csv row to the API payload.
def payload(row: dict) -> dict:
    """Build the registration JSON from a csv row."""
    return {
        "fullName": row["full_name"],
        "dob": row["dob"],
        "mobile": row["mobile"],
        "email": row["email"],
        "pan": row["pan"],
        "pinCode": row["pin_code"],
        "password": row["password"],
        "confirmPassword": row["confirm_password"],
        "consentTerms": row["consent_terms"] == "true",
        "consentKyc": row["consent_kyc"] == "true",
    }


# Every non-duplicate row: the same set of (field, code) errors as the dataset expects.
@pytest.mark.parametrize("row", ROWS, ids=[r["case_id"] for r in ROWS])
def test_registration_row_has_expected_errors(row):
    got = {(e.field, e.code) for e in validate_registration(payload(row), TODAY)}
    expected = set()
    for item in json.loads(row["expected_errors"]):
        field, code = item.split(":")
        expected.add((CAMEL.get(field, field), code))
    assert got == expected


# 17 years 364 days is under 18, exactly 18 is fine (brief scenario 2).
def test_age_boundary_one_day_before_18th_birthday():
    assert age_on(date(2008, 11, 26), TODAY) == 17
    assert age_on(date(2008, 11, 25), TODAY) == 18


# Password policy: 8+ with upper, lower, digit and special.
def test_password_policy():
    assert password_is_strong("Demo@1234")
    assert not any(
        password_is_strong(p) for p in ("demo1234", "Demo123", "DEMO@1234", "Demo@abcd", "Demo1234")
    )


# PIN ranges map to cities, anything else is Other.
def test_city_for_pin():
    ranges = [("Pune", 411001, 411062)]
    assert city_for_pin("411013", ranges) == "Pune" and city_for_pin("999999", ranges) == "Other"
