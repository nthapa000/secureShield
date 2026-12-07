"""Platform smoke tests: health check and the error envelope."""


# The health route answers ok when the database responds.
def test_health_returns_ok_with_database(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok"}


# Unknown routes use the shared envelope, not a stack trace.
def test_unknown_route_uses_error_envelope(client):
    body = client.get("/api/nope").json()
    assert body["error"]["code"] == "NOT_FOUND"
    assert body["error"]["requestId"]
