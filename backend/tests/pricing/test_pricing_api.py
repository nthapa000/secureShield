"""Pricing API tests: plans, compare, quote preview and saved quotes."""

QUERY = "members=self:35,spouse:33,son:6&cover=1000000"


# Plans are sorted by premium by default and carry the seven features.
def test_plans_sorted_by_premium_with_features(client):
    items = client.get(f"/api/plans?{QUERY}").json()["items"]
    assert [i["planId"] for i in items] == ["OI-CB", "OI-CP", "BG-FS", "HL-PH"]
    assert items[2]["popular"] is True and items[2]["features"]["pedWaitMonths"] == 24


# Filters remove plans: no_copay drops Care Basic, short_wait keeps 24 months or less.
def test_filters_no_copay_and_short_wait(client):
    def ids(filter_name: str) -> list[str]:
        url = f"/api/plans?{QUERY}&filter={filter_name}"
        return [item["planId"] for item in client.get(url).json()["items"]]

    assert ids("no_copay") == ["OI-CP", "BG-FS", "HL-PH"]
    assert ids("short_wait") == ["BG-FS", "HL-PH"]
    assert ids("maternity") == ["HL-PH"]


# Sort by waiting period puts Premier Health first.
def test_sort_by_wait_puts_shortest_first(client):
    items = client.get(f"/api/plans?{QUERY}&sort=wait").json()["items"]
    assert items[0]["planId"] == "HL-PH"


# Bad members and unknown covers are 422 with the shared envelope.
def test_bad_members_and_cover_are_422(client):
    assert (
        client.get("/api/plans?members=boss:35&cover=1000000").json()["error"]["code"]
        == "VALIDATION_ERROR"
    )
    assert client.get("/api/plans?members=self:35&cover=700000").status_code == 422


# More than 3 compare ids is 422; unknown id is 404.
def test_compare_limits_and_unknown_plan(client):
    assert client.get("/api/plans/compare?ids=OI-CB,OI-CP,BG-FS,HL-PH").status_code == 422
    assert client.get("/api/plans/compare?ids=XX-YY").status_code == 404


# Compare returns the seven features and the premium when members and cover are given.
def test_compare_with_premium(client):
    items = client.get(f"/api/plans/compare?ids=OI-CP,BG-FS,HL-PH&{QUERY}").json()["items"]
    assert [i["annualPremium"] for i in items] == [19239, 21417, 27951]


# Preview returns the breakdown with factors as strings.
def test_preview_breakdown_for_brief_scenario_7(client):
    body = {
        "planId": "BG-FS",
        "coverAmount": 1000000,
        "addons": ["CRITICAL_ILLNESS", "PERSONAL_ACCIDENT"],
        "members": [
            {"relation": "self", "age": 35},
            {"relation": "spouse", "age": 33},
            {"relation": "son", "age": 6},
        ],
    }
    data = client.post("/api/quotes/preview", json=body).json()
    assert data["totalPayable"] == 23296 and data["familyFactor"] == "1.65"
    assert data["monthlyEquivalent"] == 1941 and data["discountPct"] == "5.00"


# A family type without a factor is 422 NOT_RATED, not a guess.
def test_one_adult_one_child_is_not_rated(client):
    body = {
        "planId": "BG-FS",
        "coverAmount": 1000000,
        "members": [{"relation": "self", "age": 35}, {"relation": "son", "age": 6}],
    }
    assert client.post("/api/quotes/preview", json=body).json()["error"]["code"] == "NOT_RATED"


# Saving needs a customer, returns a reference, and only the owner can read it back.
def test_save_quote_and_ownership(client, login_as):
    body = {
        "planId": "BG-FS",
        "coverAmount": 1000000,
        "addons": [],
        "members": [
            {"relation": "self", "age": 35},
            {"relation": "spouse", "age": 33},
            {"relation": "son", "age": 6},
        ],
    }
    assert client.post("/api/quotes", json=body).status_code == 401
    neha = login_as("neha.kulkarni@example.com")
    saved = client.post("/api/quotes", json=body, headers=neha).json()
    assert saved["quoteRef"].startswith("BG-FS-10L-2026-") and saved["validTill"] == "2026-12-02"
    assert (
        client.get(f"/api/quotes/{saved['quoteRef']}", headers=neha).json()["totalPayable"] == 20346
    )
    other = client.get(
        f"/api/quotes/{saved['quoteRef']}", headers=login_as("priya.nair@example.com")
    )
    assert other.status_code == 404
    inbox = client.get("/api/me/inbox", headers=neha).json()["items"]
    assert any(saved["quoteRef"] in mail["subject"] for mail in inbox)
