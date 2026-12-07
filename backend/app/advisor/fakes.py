"""Fake LLM handlers for the advisor: deterministic, no API key needed."""

from app.ai_gateway.public import register_fake


# Always "understands" the brief's family of three, so the demo works offline.
def fake_extract_need(variables: dict) -> dict:
    """Return the extraction for a family of 3 in Pune, 10 lakh, under 25,000."""
    return {
        "members": [
            {"relation": "self", "age": 35},
            {"relation": "spouse", "age": 33},
            {"relation": "son", "age": 6},
        ],
        "city": "Pune",
        "pin_code": None,
        "cover": 1000000,
        "budget": 25000,
        "priorities": ["SHORT_WAIT"],
        "must_haves": [],
        "not_needed": ["MATERNITY"],
        "accepts_copay": False,
        "mentioned_plan_names": [],
        "mentions_serious_condition": False,
        "intent": "recommend",
    }


register_fake("advisor/extract_need", fake_extract_need)
