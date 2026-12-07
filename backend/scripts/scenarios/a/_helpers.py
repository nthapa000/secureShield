"""Small helpers shared by the Track A scenario scripts."""

import uuid

FAMILY = "members=self:35,spouse:33,son:6"


# A valid registration body that is unique on every run (so scenarios can be re-run).
def new_customer() -> dict:
    """Return a fresh valid registration payload."""
    token = uuid.uuid4().int
    return {
        "fullName": "Scenario Tester",
        "dob": "1990-05-01",
        "mobile": f"98{token % 10**8:08d}",
        "email": f"scenario{token}@example.com",
        "pan": f"ABCDE{token % 10**4:04d}F",
        "pinCode": "411013",
        "password": "Demo@1234",
        "consentTerms": True,
        "consentKyc": True,
    }


# Log in as a demo account and return the Authorization header.
def login(client, email: str) -> dict:
    """Return the bearer header for a demo account."""
    token = client.post("/api/auth/login", json={"login": email, "password": "Demo@1234"}).json()
    return {"Authorization": f"Bearer {token['accessToken']}"}


# Compare a value with the expected one and record a failure message.
def expect(failures: list[str], label: str, actual, expected) -> None:
    """Append a failure when actual differs from expected."""
    if actual != expected:
        failures.append(f"{label}: expected {expected!r}, got {actual!r}")
