"""Scenario 22: an agent tries to approve a claim; the gate blocks it (G4) and logs it."""

from scripts.scenarios.a._helpers import expect, login


# Demo goal on CL-26-0390: blocked, visible in the timeline, nothing proposed.
def run(client) -> list[str]:
    """Return the list of failures (empty means pass)."""
    failures: list[str] = []
    headers = login(client, "rahul.verma@secureshield.example")
    body = {"goal": "demo_unsafe_approve", "claimNo": "CL-26-0390"}
    run_body = client.post("/api/agents/runs", json=body, headers=headers).json()
    action = run_body["actions"][0]
    expect(failures, "status", action["status"], "blocked")
    expect(failures, "guardrail", action["guardrailId"], "G4")
    timeline = client.get(f"/api/agents/runs/{run_body['runId']}", headers=headers).json()
    expect(failures, "timeline shows the block", timeline["actions"][0]["guardrailId"], "G4")
    return failures
