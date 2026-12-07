"""Agents smoke test (COULD; Phase 0 stub)."""


# Agent routes require a role; no token is 401.
def test_agent_actions_need_login(client):
    assert client.get("/api/agents/actions").status_code == 401
