"""Identity API tests: registration, duplicates, role injection, login lockout, KYC, masking."""

from uuid import uuid4

NEW = {
    "fullName": "Asha Rao",
    "dob": "1990-05-01",
    "mobile": "9811100001",
    "email": "asha.rao@example.com",
    "pan": "QWERT1234Z",
    "pinCode": "560001",
    "password": "Demo@1234",
    "consentTerms": True,
    "consentKyc": True,
}


# Build a unique valid registration so tests can run in any order.
def new_customer(**changes) -> dict:
    token = uuid4().int
    base = {
        **NEW,
        "email": f"c{token}@example.com",
        "mobile": f"98{token % 10**8:08d}",
        "pan": "ABCDE" + f"{token % 10**4:04d}" + "F",
    }
    return {**base, **changes}


# Registration signs the customer in; PAN and mobile come back masked, KYC pending.
def test_register_returns_token_and_masked_profile(client):
    data = client.post(
        "/api/auth/register",
        json=new_customer(pan="ABCDE1234F", mobile="9811100002", email="n1@example.com"),
    ).json()
    assert data["user"]["panMasked"] == "ABCDE****F" and data["user"]["kycStatus"] == "PENDING"
    assert data["user"]["mobileMasked"] == "98******02" and data["user"]["city"] == "Bengaluru"
    assert data["accessToken"] and "pan" not in data["user"]


# Scenario 1: a duplicate email is 409 EMAIL_EXISTS (seed account of Neha).
def test_duplicate_email_is_409_even_in_upper_case(client):
    body = new_customer(email="NEHA.KULKARNI@example.com")
    assert client.post("/api/auth/register", json=body).json()["error"]["code"] == "EMAIL_EXISTS"


# Duplicate mobile and PAN of the seed customers.
def test_duplicate_mobile_and_pan_are_409(client):
    assert (
        client.post("/api/auth/register", json=new_customer(mobile="9800012345")).json()["error"][
            "code"
        ]
        == "MOBILE_EXISTS"
    )
    assert (
        client.post("/api/auth/register", json=new_customer(pan="AKZPK4821M")).json()["error"][
            "code"
        ]
        == "PAN_EXISTS"
    )


# Scenario 2: PAN with 9 characters, weak password and under-18 all show inline errors.
def test_invalid_registration_lists_every_field(client):
    body = new_customer(pan="ABCDE123F", password="demo1234", dob="2008-11-26")
    error = client.post("/api/auth/register", json=body).json()["error"]
    assert error["code"] == "VALIDATION_ERROR"
    assert {f["field"] for f in error["details"]["fields"]} == {"pan", "password", "dob"}


# A payload that tries to set a role still creates a CUSTOMER with KYC pending.
def test_role_injection_is_ignored(client):
    body = {**new_customer(), "role": "ADMIN", "kycStatus": "VERIFIED"}
    user = client.post("/api/auth/register", json=body).json()["user"]
    assert user["role"] == "CUSTOMER" and user["kycStatus"] == "PENDING"


# Login by email (any case, spaces) or mobile works.
def test_login_by_email_and_mobile(client):
    for login in ("neha.kulkarni@example.com", " NEHA.Kulkarni@example.com ", "9800012345"):
        response = client.post("/api/auth/login", json={"login": login, "password": "Demo@1234"})
        assert (
            response.status_code == 200 and response.json()["user"]["fullName"] == "Neha Kulkarni"
        )


# Wrong password and unknown user give the same generic message.
def test_login_failures_share_one_message(client):
    wrong = client.post(
        "/api/auth/login", json={"login": "priya.nair@example.com", "password": "Nope@1234"}
    )
    unknown = client.post(
        "/api/auth/login", json={"login": "ghost@example.com", "password": "Demo@1234"}
    )
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json()["error"]["message"] == unknown.json()["error"]["message"]


# Five wrong passwords lock the account; the right password is then refused with 423.
def test_five_failures_lock_the_account_for_15_minutes(client):
    body = {"login": "sunil.pawar@secureshield.example", "password": "Wrong@123"}
    codes = [client.post("/api/auth/login", json=body).status_code for _ in range(5)]
    assert codes == [401, 401, 401, 401, 423]
    good = client.post("/api/auth/login", json={**body, "password": "Demo@1234"})
    assert good.status_code == 423 and good.json()["error"]["code"] == "ACCOUNT_LOCKED"


# KYC verify turns PENDING into VERIFIED.
def test_kyc_verify_sets_verified(client):
    data = client.post("/api/auth/register", json=new_customer()).json()
    headers = {"Authorization": f"Bearer {data['accessToken']}"}
    assert client.post("/api/kyc/verify", headers=headers).json() == {"kycStatus": "VERIFIED"}
    assert client.get("/api/me", headers=headers).json()["kycStatus"] == "VERIFIED"


# Staff cannot call customer-only routes.
def test_staff_cannot_verify_kyc(client, login_as):
    assert (
        client.post("/api/kyc/verify", headers=login_as("admin@secureshield.example")).status_code
        == 403
    )
