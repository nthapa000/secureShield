"""Scenario 20: an admin switches an AI module off and on; stats stay readable."""

from scripts.scenarios.a._helpers import expect, login


# Switch advisor off, see it off, switch it back on, read the stats shape.
def run(client) -> list[str]:
    """Return the list of failures (empty means pass)."""
    failures: list[str] = []
    admin = login(client, "admin@secureshield.example")
    off = client.put("/api/admin/ai-switches/advisor", json={"enabled": False}, headers=admin)
    expect(failures, "switch off status", off.status_code, 200)
    items = client.get("/api/admin/ai-switches", headers=admin).json()["items"]
    expect(failures, "advisor is off", {i["module"]: i["enabled"] for i in items}["advisor"], False)
    client.put("/api/admin/ai-switches/advisor", json={"enabled": True}, headers=admin)
    stats = client.get("/api/admin/ai-stats", headers=admin).json()
    expect(failures, "stats has p95", "p95LatencyMs" in stats, True)
    customer = login(client, "neha.kulkarni@example.com")
    forbidden = client.get("/api/admin/ai-stats", headers=customer)
    expect(failures, "customer on admin route", forbidden.status_code, 403)
    return failures
