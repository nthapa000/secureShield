"""Scenario 18: a question the documents cannot answer gets NOT_FOUND and customer care."""

from scripts.scenarios.a._helpers import expect, login


# "Singapore" is in no approved document: no guess, no sources, follow-up required.
def run(client) -> list[str]:
    """Return the list of failures (empty means pass)."""
    failures: list[str] = []
    headers = login(client, "neha.kulkarni@example.com")
    body = {"question": "Does it cover treatment in Singapore?", "planId": "OI-CB"}
    reply = client.post("/api/ai/knowledge/ask", json=body, headers=headers).json()
    expect(failures, "mode", reply["mode"], "NOT_FOUND")
    expect(failures, "sources", reply["sources"], [])
    expect(failures, "follow up", reply["followUpRequired"], True)
    expect(failures, "next step", reply["nextStep"], "CUSTOMER_CARE")
    return failures
