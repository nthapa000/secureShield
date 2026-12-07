"""Scenario 21: the eligibility agent proposes pay 1,12,500 on CL-26-0388 and waits for a person."""

from scripts.scenarios.a._helpers import expect, login


# Run the agent as the senior claims manager; check the proposal and that nothing was decided.
def run(client) -> list[str]:
    """Return the list of failures (empty means pass)."""
    failures: list[str] = []
    headers = login(client, "rahul.verma@secureshield.example")
    body = {"goal": "claim.event", "claimNo": "CL-26-0388"}
    response = client.post("/api/agents/runs", json=body, headers=headers)
    expect(failures, "run status code", response.status_code, 201)
    last = response.json()["actions"][-1]
    expect(failures, "tool", last["tool"], "create_decision_proposal")
    expect(failures, "status", last["status"], "proposed")
    expect(failures, "proposal", last["output"]["proposal"], "PAY")
    expect(failures, "amount", last["output"]["amount"], 112500)
    expect(failures, "confidence", last["confidence"], "0.92")
    expect(failures, "required role", last["requiredRole"], "SENIOR_CLAIMS_MANAGER")
    return failures
