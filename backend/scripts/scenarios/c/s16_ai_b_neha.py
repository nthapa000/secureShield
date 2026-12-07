"""Scenario 16: Neha asks about waiting periods on Family Shield: 24 months, wording 2026.1."""

from scripts.scenarios.a._helpers import expect, login


# Ask with the plan and the policy start date from the brief; check version, source, confidence.
def run(client) -> list[str]:
    """Return the list of failures (empty means pass)."""
    failures: list[str] = []
    headers = login(client, "neha.kulkarni@example.com")
    body = {
        "question": "What is the waiting period for existing conditions on my plan?",
        "planId": "BG-FS",
        "policyStartDate": "2026-11-26",
    }
    reply = client.post("/api/ai/knowledge/ask", json=body, headers=headers).json()
    expect(failures, "mode", reply["mode"], "ANSWER")
    expect(failures, "confidence", reply["confidence"], "HIGH")
    expect(failures, "section", reply["sources"][0]["section"], "Waiting periods")
    expect(failures, "version", reply["sources"][0]["version"], "2026.1")
    expect(failures, "24 months", "24 months" in reply["answer"], True)
    return failures
