"""Scenario 17: Priya's older policy still uses wording 2025.2 (36 months)."""

from scripts.scenarios.a._helpers import expect, login


# Policy started 2026-03-31, so the version filter must pick 2025.2.
def run(client) -> list[str]:
    """Return the list of failures (empty means pass)."""
    failures: list[str] = []
    headers = login(client, "priya.nair@example.com")
    body = {
        "question": "What is the waiting period for existing conditions?",
        "planId": "BG-FS",
        "policyStartDate": "2026-03-31",
    }
    reply = client.post("/api/ai/knowledge/ask", json=body, headers=headers).json()
    expect(failures, "version", reply["sources"][0]["version"], "2025.2")
    expect(failures, "36 months", "36 months" in reply["answer"], True)
    return failures
