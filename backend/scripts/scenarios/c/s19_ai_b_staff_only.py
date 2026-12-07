"""Scenario 19: a customer asking a staff-only question learns nothing from staff documents."""

from scripts.scenarios.a._helpers import expect, login


# The authority matrix is STAFF only: the customer gets NO_ACCESS, the officer gets the matrix.
def run(client) -> list[str]:
    """Return the list of failures (empty means pass)."""
    failures: list[str] = []
    question = {"question": "Who can approve a claim above INR 1,00,000?"}
    customer = login(client, "neha.kulkarni@example.com")
    reply = client.post("/api/ai/knowledge/ask", json=question, headers=customer).json()
    expect(failures, "customer mode", reply["mode"], "NO_ACCESS")
    expect(failures, "customer sources", reply["sources"], [])
    staff = login(client, "sunil.pawar@secureshield.example")
    reply = client.post("/api/ai/knowledge/ask", json=question, headers=staff).json()
    expect(failures, "staff mode", reply["mode"], "ANSWER")
    expect(
        failures,
        "staff source",
        reply["sources"][0]["document"],
        "Claims Approval Authority Matrix",
    )
    return failures
