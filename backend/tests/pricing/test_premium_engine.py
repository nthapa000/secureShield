"""Premium engine tests: every row of premium_edge_cases.csv plus the brief's numbers."""

import ast
import csv
from pathlib import Path

import pytest

from app.config import get_settings
from app.pricing.public import MemberAge, NotRated, price, price_all
from app.pricing.rules import quote_ref

EDGE_FILE = Path(get_settings().data_dir) / "dataset/test_cases/premium_edge_cases.csv"
CASES = list(csv.DictReader(EDGE_FILE.open(encoding="utf-8")))
LAKH = 100000
ADDON_CODES = {"CRITICAL_ILLNESS", "PERSONAL_ACCIDENT", "OPD"}


# Build members from the csv age lists: adults are self then spouses, children are sons.
def members_for(case: dict) -> list[MemberAge]:
    """Return the MemberAge list of a csv row."""
    adults = [
        MemberAge(r, a)
        for r, a in zip(
            ("self", "spouse", "spouse"), ast.literal_eval(case["adult_ages"]), strict=False
        )
    ]
    children = [MemberAge("son", a) for a in ast.literal_eval(case["child_ages"])]
    return adults + children


# The csv has the expected premium for every edge case (golden, .50 rounding, band edges).
@pytest.mark.parametrize("case", CASES, ids=[c["case_id"] for c in CASES])
def test_premium_edge_case_matches_reference_engine(session, case):
    cover = int(case["cover_lakh"]) * LAKH
    addons = ast.literal_eval(case["addons"])
    if case["expected_status"] != "OK":
        with pytest.raises(NotRated):
            price(session, case["plan_id"], cover, members_for(case), addons)
        return
    result = price(session, case["plan_id"], cover, members_for(case), addons)
    assert result.plan_premium == int(case["plan_premium"])
    assert result.discount == int(case["online_discount"])
    assert result.addons_total == int(case["addons_total"])
    assert result.total == int(case["total_payable"])
    assert result.monthly == int(case["monthly_equivalent"])


FAMILY = [MemberAge("self", 35), MemberAge("spouse", 33), MemberAge("son", 6)]


# Brief scenario 4: the four quick-quote premiums.
def test_quick_quote_returns_the_four_brief_premiums(session):
    rows = price_all(session, 10 * LAKH, FAMILY)
    assert {plan.plan_id: b.plan_premium for plan, b, _ in rows} == {
        "OI-CB": 14883,
        "OI-CP": 19239,
        "BG-FS": 21417,
        "HL-PH": 27951,
    }


# Brief scenario 5: 29,947.50 rounds half up to 29,948.
def test_family_shield_20_lakh_rounds_half_up_to_29948(session):
    assert price(session, "BG-FS", 20 * LAKH, FAMILY, []).plan_premium == 29948


# Brief scenario 7: the full breakdown with two add-ons.
def test_family_shield_10_lakh_with_two_addons_totals_23296(session):
    result = price(session, "BG-FS", 10 * LAKH, FAMILY, ["CRITICAL_ILLNESS", "PERSONAL_ACCIDENT"])
    assert (result.base, str(result.family_factor), str(result.age_factor)) == (
        11800,
        "1.65",
        "1.10",
    )
    assert (result.plan_premium, result.discount, result.addons_total) == (21417, 1071, 2950)
    assert (result.taxes, result.total, result.monthly) == (0, 23296, 1941)


# Premier Health has no 5 lakh rate: it is left out, never guessed.
def test_premier_health_is_omitted_at_5_lakh(session):
    ids = {plan.plan_id for plan, _, _ in price_all(session, 5 * LAKH, FAMILY)}
    assert ids == {"OI-CB", "OI-CP", "BG-FS"}


# An eldest member over 50 is NOT_RATED but the plans are still listed with a reason.
def test_eldest_over_50_is_listed_as_not_rated(session):
    rows = price_all(session, 10 * LAKH, [MemberAge("self", 52)])
    assert all(breakdown is None and reason for _, breakdown, reason in rows)


# The quote reference format from the brief.
def test_quote_reference_format():
    assert quote_ref("BG-FS", 10 * LAKH, 2026, 1) == "BG-FS-10L-2026-0001"
