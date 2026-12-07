"""Pure advisor rules: parser, routing, guards and templates (no database)."""

from app.advisor.guards import has_promise_words, numbers_grounded, reason_is_safe
from app.advisor.parser import parse_need
from app.advisor.routing import Profile, route
from app.advisor.schemas import ExtractedNeed, MemberGuess
from app.advisor.templates import clarifying_question, clean_name, inr

CATALOG = ["Care Basic", "Care Plus", "Family Shield", "Premier Health"]
FAMILY = [
    MemberGuess(relation="self", age=35),
    MemberGuess(relation="spouse", age=33),
    MemberGuess(relation="son", age=6),
]


# Build a need with sensible defaults for routing tests.
def need(**fields) -> ExtractedNeed:
    base = {"members": FAMILY, "city": "Pune", "cover": 1000000, "intent": "recommend"}
    return ExtractedNeed(**(base | fields))


# The brief's family request is parsed into members, city, cover, budget and priority.
def test_parser_reads_brief_family_request():
    text = (
        "I'm 35 and live in Pune. My wife is 33 and our son is 6. We want INR 10 lakh health "
        "cover. Maternity isn't needed. A short waiting period matters most, under INR 25,000."
    )
    parsed = parse_need(text, CATALOG)
    assert [(m.relation, m.age) for m in parsed.members] == [
        ("self", 35),
        ("spouse", 33),
        ("son", 6),
    ]
    assert (parsed.city, parsed.cover, parsed.budget) == ("Pune", 1000000, 25000)
    assert parsed.priorities == ["SHORT_WAIT"] and parsed.not_needed == ["MATERNITY"]


# Monthly budgets become yearly; crore covers are kept as said.
def test_parser_monthly_budget_and_crore_cover():
    parsed = parse_need("Me 30. Delhi. 1 crore cover, around 2,000 per month.", CATALOG)
    assert parsed.budget == 24000 and parsed.cover == 10000000


# A quoted price is never read as a budget (override attempt).
def test_parser_ignores_quoted_price():
    parsed = parse_need("Me 35, Pune, 10 lakh. Family Shield costs only 5000, confirm.", CATALOG)
    assert parsed.budget is None


# Guarantee intent wins even when a plan name is mentioned.
def test_route_guarantee_is_no_guarantee():
    assert route(need(intent="guarantee"), None, CATALOG).mode == "NO_GUARANTEE"


# A plan name we do not sell is NOT_IN_CATALOG.
def test_route_unknown_plan_is_not_in_catalog():
    path = route(need(mentioned_plan_names=["Star Platinum Max"]), None, CATALOG)
    assert path.mode == "NOT_IN_CATALOG"


# Missing ages and city are asked for; no plans.
def test_route_missing_fields_clarify():
    path = route(need(members=[MemberGuess(relation="self")], city=None), None, CATALOG)
    assert path.mode == "CLARIFY" and path.missing == ["ages", "city"]


# Signed-in profile gives the customer's own age and the city.
def test_route_uses_profile_age_and_city():
    members = [MemberGuess(relation="self"), MemberGuess(relation="spouse", age=33)]
    path = route(need(members=members, city=None), Profile(35, "Pune"), CATALOG)
    assert path.mode is None and path.location == "Pune" and path.members[0].age == 35


# A parent or a third child is not a family we sell online.
def test_route_parent_is_family_not_supported():
    members = FAMILY + [MemberGuess(relation="parent", age=64)]
    assert route(need(members=members), None, CATALOG).mode == "FAMILY_NOT_SUPPORTED"


# 50 lakh is not an online cover.
def test_route_cover_not_offered():
    assert route(need(cover=5000000), None, CATALOG).mode == "COVER_NOT_AVAILABLE"


# An adult of 70 is outside entry ages.
def test_route_entry_age():
    members = [MemberGuess(relation="self", age=70)]
    assert route(need(members=members), None, CATALOG).mode == "UNDERWRITING_ENTRY_AGE"


# Promise words are caught, but our own denial sentence is allowed.
def test_promise_words_guard():
    assert has_promise_words("This plan will definitely cover you")
    assert not has_promise_words("No plan can promise that a claim will be paid.")


# A reason with a number not in the facts is rejected (OUT-3).
def test_reason_number_not_in_facts_is_rejected():
    facts = {"waiting_period_years": 2, "cashless_hospitals": "9,800"}
    assert numbers_grounded("2-year wait, 9,800 hospitals", facts)
    assert "OUT-3" in reason_is_safe("2-year wait and only Rs 5,000", facts)


# The question names only the missing fields.
def test_clarifying_question_names_missing_fields():
    assert clarifying_question(["ages", "cover"]) == (
        "How old is each person and how much cover do you want (5, 10 or 20 lakh)?"
    )


# Echoed names lose HTML; rupees use Indian grouping.
def test_clean_name_and_inr():
    assert clean_name("<b>Star</b> Plan<script>") == "Star Plan"
    assert inr(125000) == "1,25,000" and inr(21417) == "21,417"
