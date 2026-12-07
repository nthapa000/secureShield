"""Scenario 1: register a new customer; a duplicate email is rejected."""

from scripts.scenarios.a._helpers import expect, new_customer


# Register, check masking and KYC status, then try the same email again.
def run(client) -> list[str]:
    """Return the list of failures (empty means pass)."""
    failures: list[str] = []
    body = new_customer()
    first = client.post("/api/auth/register", json=body)
    expect(failures, "register status", first.status_code, 201)
    user = first.json().get("user", {})
    expect(failures, "KYC status", user.get("kycStatus"), "PENDING")
    expect(failures, "PAN masked", user.get("panMasked", "")[5:9], "****")
    again = client.post("/api/auth/register", json=body)
    expect(
        failures, "duplicate email code", again.json().get("error", {}).get("code"), "EMAIL_EXISTS"
    )
    return failures
