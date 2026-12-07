"""Identity smoke tests (Phase 0 stubs)."""


# The stub snapshot is Neha, 35, Pune, verified (MAIN_PLAN 18.3).
def test_stub_customer_is_neha_in_pune(session):
    from uuid import uuid4

    from app.identity.public import get_customer

    customer = get_customer(session, uuid4())
    assert (customer.age, customer.city, customer.kyc_status) == (35, "Pune", "VERIFIED")


# A stub login returns a token that /api/me accepts.
def test_login_token_opens_me(client):
    token = client.post("/api/auth/login", json={"login": "x", "password": "y"}).json()[
        "accessToken"
    ]
    response = client.get("/api/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200


# No token means 401 with the shared code.
def test_me_without_token_is_unauthenticated(client):
    assert client.get("/api/me").json()["error"]["code"] == "UNAUTHENTICATED"
