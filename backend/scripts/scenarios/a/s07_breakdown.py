"""Scenario 7: Family Shield 10 lakh with critical illness and personal accident: 23,296."""

from scripts.scenarios.a._helpers import expect


# Base 11,800 x 1.65 x 1.10 = 21,417; discount 1,071; add-ons 2,950; taxes 0.
def run(client) -> list[str]:
    """Return the list of failures (empty means pass)."""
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
    failures: list[str] = []
    for key, value in {
        "basePremium": 11800,
        "planPremium": 21417,
        "discount": 1071,
        "addonsTotal": 2950,
        "taxes": 0,
        "totalPayable": 23296,
        "monthlyEquivalent": 1941,
    }.items():
        expect(failures, key, data.get(key), value)
    return failures
