"""Scenario 5: Family Shield at 20 lakh is 29,948 on the plans page and in the breakdown."""

from scripts.scenarios.a._helpers import FAMILY, expect


# 29,947.50 rounds half up to 29,948 on every screen.
def run(client) -> list[str]:
    """Return the list of failures (empty means pass)."""
    failures: list[str] = []
    items = client.get(f"/api/plans?{FAMILY}&cover=2000000").json()["items"]
    expect(
        failures,
        "plans page",
        next(i["annualPremium"] for i in items if i["planId"] == "BG-FS"),
        29948,
    )
    body = {
        "planId": "BG-FS",
        "coverAmount": 2000000,
        "members": [
            {"relation": "self", "age": 35},
            {"relation": "spouse", "age": 33},
            {"relation": "son", "age": 6},
        ],
    }
    expect(
        failures,
        "breakdown",
        client.post("/api/quotes/preview", json=body).json()["planPremium"],
        29948,
    )
    return failures
