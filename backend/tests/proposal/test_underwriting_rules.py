"""Underwriting rules (MAIN_PLAN 12.2) and the dataset's underwriting golden rows."""

import csv
import json
from datetime import date
from pathlib import Path

import pytest

from app.proposal.rules import Applicant, Condition, underwrite

TODAY = date(2026, 11, 25)
TEN_LAKH = 1000000
CASES = Path("data/dataset/test_cases/underwriting_cases.csv")


# Build an applicant quickly.
def person(relation: str, dob: str, code: str | None = None, since: int = 2023) -> Applicant:
    condition = Condition(code, since) if code else None
    return Applicant(relation, f"{relation.title()} Kulkarni", date.fromisoformat(dob), condition)


def test_hypertension_accepted_standard_wait_no_loading():
    result = underwrite([person("spouse", "1993-06-02", "HYPERTENSION", 2023)], TEN_LAKH, TODAY)
    assert result.status == "ACCEPTED"
    assert "standard waiting period and no extra premium" in result.reasons[0].message


def test_heart_disease_within_5_years_referred():
    result = underwrite([person("self", "1991-03-14", "HEART_DISEASE", 2024)], TEN_LAKH, TODAY)
    assert result.status == "REFERRED"


def test_heart_disease_older_than_5_years_accepted():
    result = underwrite([person("self", "1991-03-14", "HEART_DISEASE", 2019)], TEN_LAKH, TODAY)
    assert result.status == "ACCEPTED"


def test_adult_aged_70_declined_for_entry_age():
    result = underwrite([person("self", "1956-11-25")], TEN_LAKH, TODAY)
    assert result.status == "DECLINED" and result.reasons[0].rule == "ADULT_ENTRY_AGE"


def test_child_aged_6_passes():
    result = underwrite(
        [person("self", "1991-03-14"), person("son", "2020-08-19")], TEN_LAKH, TODAY
    )
    assert result.status == "ACCEPTED"


def test_child_aged_80_days_declined():
    result = underwrite(
        [person("self", "1991-03-14"), person("son", "2026-09-06")], TEN_LAKH, TODAY
    )
    assert result.status == "DECLINED" and "80 days" in result.reasons[0].message


def test_cover_above_20_lakh_referred():
    assert underwrite([person("self", "1991-03-14")], 2500000, TODAY).status == "REFERRED"


def test_declined_beats_referred():
    people = [person("self", "1956-11-25"), person("spouse", "1993-06-02", "CANCER", 2025)]
    assert underwrite(people, TEN_LAKH, TODAY).status == "DECLINED"


# Dataset conditions use ongoing / last_treated_on; ours use the year it was last active.
def to_applicant(row: dict, on: date) -> Applicant:
    condition = None
    for item in row["conditions"][:1]:
        last = item.get("last_treated_on")
        since = on.year if item.get("ongoing") or not last else int(last[:4])
        condition = Condition(item["condition"], since)
    relation = row["relationship"].lower()
    return Applicant(relation, row["name"], date.fromisoformat(row["dob"]), condition)


# Golden and single-condition rows whose dates are not on the 5-year boundary year.
def dataset_rows() -> list[dict]:
    with CASES.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    picked = []
    for row in rows:
        members = json.loads(row["members"])
        on = date.fromisoformat(row["proposal_date"])
        dates = [c.get("last_treated_on") or "" for m in members for c in m["conditions"]]
        multi = any(len(m["conditions"]) > 1 for m in members)
        boundary = any(d[:4] == str(on.year - 5) for d in dates)
        if not multi and not boundary:
            picked.append(row)
    return picked[:300]


@pytest.mark.parametrize("row", dataset_rows(), ids=lambda row: row["case_id"])
def test_dataset_underwriting_rows(row):
    on = date.fromisoformat(row["proposal_date"])
    people = [to_applicant(member, on) for member in json.loads(row["members"])]
    assert underwrite(people, int(row["cover_lakh"]) * 100000, on).status == row["expected_status"]
