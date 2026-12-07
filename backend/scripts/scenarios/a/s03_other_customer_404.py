"""Scenario 3: another customer's record is 404, never 403 (quote here; others by B and C)."""

from scripts.scenarios.a._helpers import expect, login


# Neha saves a quote; Priya asking for it gets 404.
def run(client) -> list[str]:
    """Return the list of failures (empty means pass)."""
    failures: list[str] = []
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
    ref = client.post(
        "/api/quotes", json=body, headers=login(client, "neha.kulkarni@example.com")
    ).json()
    other = client.get(
        f"/api/quotes/{ref['quoteRef']}", headers=login(client, "priya.nair@example.com")
    )
    expect(failures, "other customer status", other.status_code, 404)
    expect(
        failures, "no token status", client.get(f"/api/quotes/{ref['quoteRef']}").status_code, 401
    )
    return failures
