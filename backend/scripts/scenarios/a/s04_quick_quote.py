"""Scenario 4: quick quote for 35, 33 and 6 in Pune, 10 lakh: 14,883 / 19,239 / 21,417 / 27,951."""

from scripts.scenarios.a._helpers import FAMILY, expect


# The four premiums come from the one engine.
def run(client) -> list[str]:
    """Return the list of failures (empty means pass)."""
    items = client.get(f"/api/plans?{FAMILY}&cover=1000000&pin=411013").json()["items"]
    failures: list[str] = []
    expect(
        failures,
        "premiums",
        {i["planId"]: i["annualPremium"] for i in items},
        {"OI-CB": 14883, "OI-CP": 19239, "BG-FS": 21417, "HL-PH": 27951},
    )
    return failures
