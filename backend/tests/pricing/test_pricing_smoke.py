"""Pricing smoke tests: the stub returns the brief's numbers."""

from app.pricing.public import MemberAge, price

FAMILY = [MemberAge("self", 35), MemberAge("spouse", 33), MemberAge("son", 6)]


# Brief: Family Shield 10 lakh with two add-ons totals 23,296.
def test_family_shield_10_lakh_with_addons_totals_23296(session):
    result = price(session, "BG-FS", 1000000, FAMILY, ["CRITICAL_ILLNESS", "PERSONAL_ACCIDENT"])
    assert (result.plan_premium, result.discount, result.addons_total) == (21417, 1071, 2950)
    assert (result.total, result.monthly) == (23296, 1941)


# The plans endpoint lists four plans with the brief's four premiums.
def test_plans_endpoint_lists_four_brief_premiums(client):
    url = "/api/plans?members=self:35,spouse:33,son:6&cover=1000000"
    premiums = {i["planId"]: i["annualPremium"] for i in client.get(url).json()["items"]}
    assert premiums == {"OR-CB": 14883, "OR-CP": 19239, "BG-FS": 21417, "HL-PH": 27951}
