"""Shared test steps for Track B: the brief's family quote and an accepted proposal."""

NEHA = "neha.kulkarni@example.com"
PRIYA = "priya.nair@example.com"
FAMILY_QUOTE = {
    "planId": "BG-FS",
    "coverAmount": 1000000,
    "members": [
        {"relation": "self", "age": 35},
        {"relation": "spouse", "age": 33},
        {"relation": "son", "age": 6},
    ],
    "addons": ["CRITICAL_ILLNESS", "PERSONAL_ACCIDENT"],
}


# The brief's family on the proposal form; Aditya declares hypertension (scenario 8).
def family_members(aditya_condition: dict | None = None) -> list[dict]:
    return [
        {"relation": "self", "fullName": "Neha Kulkarni", "dob": "1991-03-14", "condition": None},
        {
            "relation": "spouse",
            "fullName": "Aditya Kulkarni",
            "dob": "1993-06-02",
            "condition": aditya_condition
            or {"code": "HYPERTENSION", "details": "On medication", "sinceYear": 2023},
        },
        {"relation": "son", "fullName": "Aarav Kulkarni", "dob": "2020-08-19", "condition": None},
    ]


# Save the brief's Family Shield quote (total 23,296) and return its reference.
def make_quote(client, headers) -> str:
    response = client.post("/api/quotes", json=FAMILY_QUOTE, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()["quoteRef"]


# A full proposal body for a quote.
def proposal_body(quote_ref: str, members: list[dict] | None = None) -> dict:
    return {
        "quoteRef": quote_ref,
        "members": members or family_members(),
        "nominee": {"name": "Aditya Kulkarni", "relationship": "SPOUSE", "sharePct": 100},
        "address": {"line1": "12 Baner Road", "city": "Pune", "pinCode": "411045"},
        "declarations": {"infoTrue": True, "wordingRead": True},
        "renewalOfPolicyNo": None,
    }


# Quote plus proposal as Neha; returns the proposal JSON.
def make_proposal(client, login_as, members: list[dict] | None = None) -> dict:
    headers = login_as(NEHA)
    body = proposal_body(make_quote(client, headers), members)
    response = client.post("/api/proposals", json=body, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()
