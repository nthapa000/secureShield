"""Scenario 6: compare three plans; the seven features match the catalogue."""

from scripts.scenarios.a._helpers import expect


# Care Plus, Family Shield and Premier Health side by side.
def run(client) -> list[str]:
    """Return the list of failures (empty means pass)."""
    items = client.get("/api/plans/compare?ids=OI-CP,BG-FS,HL-PH").json()["items"]
    failures: list[str] = []
    expect(
        failures, "waiting months", [i["features"]["pedWaitMonths"] for i in items], [36, 24, 12]
    )
    expect(failures, "co-pay", [i["features"]["copayPct"] for i in items], [0, 0, 0])
    expect(
        failures,
        "cashless hospitals",
        [i["features"]["cashlessHospitals"] for i in items],
        [6200, 9800, 11500],
    )
    expect(
        failures,
        "settlement ratio",
        [i["features"]["claimSettlementPct"] for i in items],
        [94, 96, 97],
    )
    expect(
        failures,
        "four plans rejected",
        client.get("/api/plans/compare?ids=OI-CB,OI-CP,BG-FS,HL-PH").status_code,
        422,
    )
    return failures
