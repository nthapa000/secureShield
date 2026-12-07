"""Fake LLM handlers for the advisor: deterministic, no API key needed (LLM_PROVIDER=fake)."""

import json

from app.advisor.parser import parse_need
from app.ai_gateway.public import register_fake


# extract_need: the rule-based parser stands in for the small model.
def fake_extract_need(variables: dict) -> dict:
    """Return the extracted need for the masked message as a plain dict."""
    catalog_names = json.loads(variables.get("catalog_names_json", "[]"))
    return parse_need(variables["message"], catalog_names).model_dump()


# write_reasons: one factual reason per plan, built from the facts the code sent.
def fake_write_reasons(variables: dict) -> dict:
    """Return reasons that only use numbers from the facts."""
    reasons = []
    for facts in json.loads(variables["facts_json"]):
        reason = (
            f"{facts['waiting_period_years']}-year waiting period, "
            f"{facts['copay_pct']}% co-payment, {facts['cashless_hospitals']} cashless hospitals."
        )
        reasons.append({"plan_id": facts["plan_id"], "reason": reason})
    return {"reasons": reasons}


register_fake("advisor/extract_need", fake_extract_need)
register_fake("advisor/write_reasons", fake_write_reasons)
