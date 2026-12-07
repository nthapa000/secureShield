"""Fixed customer texts for the advisor, filled in by code (never by the model)."""

import html
import re

from app.pricing.public import PlanFacts

DISCLAIMER = (
    "Guidance only. Premiums are indicative until purchase. "
    "No plan can promise that a claim will be paid."
)
FALLBACK_MESSAGE = "The advisor is not available right now. You can still compare plans."
OUT_OF_SCOPE_MESSAGE = (
    "I can only help you choose a health plan from our catalog, and I cannot give medical "
    "advice. Tell me who should be covered, their ages, your city and the cover you want."
)
ENTRY_AGE_NOTE = (
    "A member is outside the entry ages (adults 18 to 65, children 91 days to 25 years); "
    "a proposal may be declined by underwriting."
)
FAMILY_NOT_SUPPORTED_QUESTION = (
    "Plans here cover you, your spouse and up to two children. Parents or a third child "
    "cannot be added. Which members should I include?"
)
COVER_NOT_AVAILABLE_QUESTION = (
    "Online quotes are available for INR 5, 10 or 20 lakh. Cover above INR 20 lakh needs "
    "medical tests and an underwriter. Would 5, 10 or 20 lakh work?"
)
NO_FEATURE_QUESTION = "No plan has the required feature. Would you like to relax it?"
NO_BUDGET_QUESTION = "No plan fits the budget. Can the budget change?"
MAX_NAME_CHARS = 60
MONTHS_IN_YEAR = 12

# Question part for each missing field, in the order they are asked.
MISSING_FIELD_TEXT = {
    "members": "who should be covered",
    "ages": "how old is each person",
    "cover": "how much cover do you want (5, 10 or 20 lakh)",
    "city": "which city you live in (or your PIN code)",
}


# Indian digit grouping without a currency sign: 125000 -> "1,25,000".
def inr(amount: int) -> str:
    """Format whole rupees with Indian grouping."""
    digits = str(amount)
    if len(digits) <= 3:
        return digits
    head, tail = digits[:-3], digits[-3:]
    groups = [head[max(0, end - 2) : end] for end in range(len(head), 0, -2)]
    return ",".join(reversed(groups)) + "," + tail


# One question naming only the missing fields, e.g. "Who should be covered and ...?".
def clarifying_question(missing: list[str]) -> str:
    """Build the clarifying question from the missing field names."""
    parts = [MISSING_FIELD_TEXT[name] for name in MISSING_FIELD_TEXT if name in missing]
    if len(parts) == 1:
        sentence = parts[0]
    else:
        sentence = ", ".join(parts[:-1]) + " and " + parts[-1]
    return sentence[0].upper() + sentence[1:] + "?"


# No-promise answer; the waiting period example comes from plan data.
def no_guarantee_message(example_plan: PlanFacts | None) -> str:
    """Explain that no claim can be promised, pointing to waiting periods and exclusions."""
    text = (
        "No plan can promise that every claim will be paid. Claims are decided against the "
        "policy wording, including waiting periods and exclusions."
    )
    if example_plan is not None:
        years = example_plan.ped_wait_months // MONTHS_IN_YEAR
        text += (
            f" {example_plan.plan_name}, for example, has a {years}-year waiting period "
            "for declared conditions."
        )
    return text + " Would you like me to look up the wording in Ask SecureShield?"


# Make user text safe to echo: no HTML, no markup, short.
def clean_name(text: str) -> str:
    """Strip tags and unsafe characters from a name the customer typed."""
    no_tags = re.sub(r"<[^>]*>", "", text)
    safe = re.sub(r"[^\w .&'-]", "", html.unescape(no_tags))
    return safe.strip()[:MAX_NAME_CHARS]


# "We do not offer X. Our plans are A, B, C and D."
def not_in_catalog_message(names: list[str], catalog: list[PlanFacts]) -> str:
    """Say what we do not offer and list the real plans."""
    cleaned = [clean_name(name) for name in names if clean_name(name)]
    what = cleaned[0] if cleaned else "that product"
    plan_names = [plan.plan_name for plan in catalog]
    listed = ", ".join(plan_names[:-1]) + " and " + plan_names[-1] if plan_names else ""
    return f"We do not offer {what}. Our health plans are {listed}."
