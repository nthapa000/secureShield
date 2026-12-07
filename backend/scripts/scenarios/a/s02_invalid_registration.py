"""Scenario 2: PAN of 9 characters, weak password and under 18 give inline errors."""

from scripts.scenarios.a._helpers import expect, new_customer


# One request with three bad fields must list all three.
def run(client) -> list[str]:
    """Return the list of failures (empty means pass)."""
    body = {**new_customer(), "pan": "ABCDE123F", "password": "demo1234", "dob": "2008-11-26"}
    response = client.post("/api/auth/register", json=body)
    fields = {
        f["field"] for f in response.json().get("error", {}).get("details", {}).get("fields", [])
    }
    failures: list[str] = []
    expect(failures, "status", response.status_code, 422)
    expect(failures, "error fields", fields, {"pan", "password", "dob"})
    return failures
