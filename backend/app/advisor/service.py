"""The advisor pipeline (MAIN_PLAN 12a.3): guard, extract, route, price, rank, explain, guard.

The model only extracts the need and words the reasons. Code decides the mode, filters and
ranks, and every premium comes from pricing.public.price_all (the one engine).
"""

import json
import time
from urllib.parse import urlencode
from uuid import UUID

from sqlalchemy.orm import Session

from app.advisor import (
    fakes,  # noqa: F401  (registers the fake handlers)
    guards,
    templates,
)
from app.advisor.parser import parse_need
from app.advisor.ranking import Ranked, Shortlist, plan_facts, shortlist, template_reason
from app.advisor.routing import OFFERED_COVERS, Profile, Route, family_supported, route
from app.advisor.schemas import (
    MAX_ADVISOR_CHARS,
    AdvisorResponse,
    ExcludedPlan,
    ExtractedNeed,
    Fallback,
    PlanReasons,
    Recommendation,
)
from app.ai_gateway.public import AiTrace, AiUnavailable, complete, finish_trace, start_trace
from app.pricing.public import NotRated, PlanFacts, list_plans, price_all
from app.proposal.public import screen_need
from app.shared.masking import mask_pii

LAKH = 100000
OUTCOME_BY_MODE = {"CLARIFY": "clarify", "FALLBACK": "fallback"}
FILTER_BY_PRIORITY = {"SHORT_WAIT": "short_wait", "NO_COPAY": "no_copay"}


# Entry point used by the router and the eval: always returns a valid response.
def advise(session: Session, user_id: UUID, message: str, profile: Profile | None) -> dict:
    """Run the advisor for one message and log the trace."""
    try:
        trace = start_trace(session, "advisor", user_id, message, MAX_ADVISOR_CHARS)
    except AiUnavailable as error:  # kill switch: no trace was opened, so open one to log it
        trace = AiTrace("advisor", user_id, mask_pii(message), time.monotonic(), ["KILL-1"])
        return finish(session, trace, fallback_response(error.reason, trace.input_masked))
    catalog = list_plans(session)
    catalog_names = [plan.plan_name for plan in catalog]
    variables = {
        "message": trace.input_masked,
        "profile_age": profile.age if profile else "unknown",
        "profile_city": profile.city if profile else "unknown",
        "catalog_names_json": json.dumps(catalog_names),
    }
    try:
        need = complete(trace, "advisor/extract_need", variables, ExtractedNeed, "small")
    except AiUnavailable as error:
        return finish(session, trace, fallback_response(error.reason, trace.input_masked))
    response = respond(session, trace, need, route(need, profile, catalog_names), catalog)
    return finish(session, trace, response)


# Validate, log and return the response as camelCase JSON.
def finish(session: Session, trace: AiTrace, response: AdvisorResponse) -> dict:
    """Write the trace with the outcome and return the response dict."""
    output = response.model_dump(by_alias=True)
    outcome = OUTCOME_BY_MODE.get(response.mode, "ok")
    finish_trace(session, trace, output=output, outcome=outcome)
    return output


# Build the response for the route: a fixed template, or priced and ranked plans.
def respond(
    session: Session, trace: AiTrace, need: ExtractedNeed, path: Route, catalog: list[PlanFacts]
) -> AdvisorResponse:
    """Return the response for an extracted need."""
    base = AdvisorResponse(
        mode=path.mode or "RECOMMEND",
        interpreted_requirement=describe(need, path),
        members=known_ages(need, path),
        cover_amount=need.cover,
        budget=need.budget,
        disclaimer=templates.DISCLAIMER,
    )
    if path.mode is not None:
        return template_response(base, need, path, catalog)
    try:
        priced = price_all(session, need.cover, path.members)
    except NotRated:  # cannot happen after routing, but never crash the advisor
        return base.model_copy(update={"mode": "FAMILY_NOT_SUPPORTED"})
    ranked = shortlist(need, catalog, priced)
    return ranked_response(trace, base, need, path, ranked)


# Fixed answers for every mode decided by routing.
def template_response(
    base: AdvisorResponse, need: ExtractedNeed, path: Route, catalog: list[PlanFacts]
) -> AdvisorResponse:
    """Fill in the question or message for a routed mode (no plans, no premiums)."""
    if path.mode == "NO_GUARANTEE":
        mentioned = [p for p in catalog if p.plan_name in need.mentioned_plan_names]
        example = mentioned[0] if mentioned else next(iter(catalog), None)
        return base.model_copy(update={"message": templates.no_guarantee_message(example)})
    if path.mode == "NOT_IN_CATALOG":
        names = [n for n in need.mentioned_plan_names if n not in {p.plan_name for p in catalog}]
        text = templates.not_in_catalog_message(names, catalog)
        return base.model_copy(update={"message": text})
    if path.mode == "CLARIFY":
        question = templates.clarifying_question(path.missing)
        return base.model_copy(update={"clarifying_question": question})
    if path.mode == "UNDERWRITING_ENTRY_AGE":
        note = templates.ENTRY_AGE_NOTE
        return base.model_copy(update={"message": note, "notes": [note]})
    questions = {
        "FAMILY_NOT_SUPPORTED": templates.FAMILY_NOT_SUPPORTED_QUESTION,
        "COVER_NOT_AVAILABLE": templates.COVER_NOT_AVAILABLE_QUESTION,
    }
    if path.mode in questions:
        return base.model_copy(update={"clarifying_question": questions[path.mode]})
    return base.model_copy(update={"message": templates.OUT_OF_SCOPE_MESSAGE})


# Plans from the engine, ordered by code, explained by the model (or a template).
def ranked_response(
    trace: AiTrace, base: AdvisorResponse, need: ExtractedNeed, path: Route, ranked: Shortlist
) -> AdvisorResponse:
    """Return the RECOMMEND, NO_MATCH or NOT_RATED response."""
    if ranked.mode == "NOT_RATED":
        message = f"{ranked.not_rated_reason} Please ask for an underwriter quote."
        return base.model_copy(update={"mode": "NOT_RATED", "message": message})
    reasons = write_reasons(trace, need, ranked.recommendations)
    flags = ["UNDERWRITING_MAY_REFER"] if need.mentions_serious_condition else []
    recommendations = [
        recommendation(item, reasons[item.plan.plan_id], need.budget, flags)
        for item in ranked.recommendations
    ]
    excluded = [
        ExcludedPlan(plan_id=p.plan_id, plan_name=p.plan_name, why=w) for p, w in ranked.excluded
    ]
    notes = [
        n.message for n in screen_need(path.members, need.cover, need.mentions_serious_condition)
    ]
    question = None
    if ranked.mode == "NO_MATCH":
        question = (
            templates.NO_BUDGET_QUESTION if recommendations else templates.NO_FEATURE_QUESTION
        )
    return base.model_copy(
        update={
            "mode": ranked.mode,
            "recommendations": recommendations,
            "excluded_plans": excluded,
            "clarifying_question": question,
            "notes": notes,
        }
    )


# One recommendation card; the premium is the engine value, never a model number.
def recommendation(item: Ranked, reason: str, budget: int | None, flags: list[str]):
    """Build a Recommendation with the budget label and difference."""
    above_by = max(0, item.premium - budget) if budget is not None else 0
    return Recommendation(
        plan_id=item.plan.plan_id,
        insurer=item.plan.insurer,
        plan_name=item.plan.plan_name,
        annual_premium=item.premium,
        reason=reason,
        within_budget=above_by == 0,
        above_budget_by=above_by,
        flags=(["ABOVE_BUDGET"] if above_by else []) + flags,
    )


# Ask the model for reasons once; any failure or guard hit falls back to the template.
def write_reasons(trace: AiTrace, need: ExtractedNeed, items: list[Ranked]) -> dict[str, str]:
    """Return plan id to a safe reason."""
    priority = need.priorities[0] if need.priorities else None
    facts = {item.plan.plan_id: plan_facts(item, need.budget) for item in items}
    reasons = {item.plan.plan_id: template_reason(item, priority, need.budget) for item in items}
    if not items:
        return reasons
    variables = {"facts_json": json.dumps(list(facts.values())), "priority": priority or "none"}
    try:
        written = complete(trace, "advisor/write_reasons", variables, PlanReasons, "small")
    except AiUnavailable:
        return reasons
    for entry in written.reasons:
        if entry.plan_id not in facts:  # OUT-2: unknown plan id from the model is ignored
            trace.guard_hits.append("OUT-2")
            continue
        hits = guards.reason_is_safe(entry.reason, facts[entry.plan_id])
        trace.guard_hits.extend(hits)
        if not hits:
            reasons[entry.plan_id] = entry.reason.strip()
    return reasons


# Ages known so far: the routed members (with the profile age) or the extracted ones.
def known_ages(need: ExtractedNeed, path: Route) -> list[int]:
    """Return the members' ages that are known."""
    if path.members:
        return [member.age for member in path.members]
    return [m.age for m in need.members or [] if m.age is not None]


# "Family of 3 (35, 33, 6), Pune, INR 10 lakh, short wait first, under INR 25,000".
def describe(need: ExtractedNeed, path: Route) -> str | None:
    """Restate the need in one plain line (built by code from the extraction)."""
    parts = []
    ages = known_ages(need, path)
    if need.members:
        count = len(need.members)
        who = "Just you" if count == 1 else f"Family of {count}"
        parts.append(f"{who} ({', '.join(str(a) for a in ages)})" if ages else who)
    if path.location:
        parts.append(templates.clean_name(path.location))
    if need.cover:
        parts.append(f"INR {templates.inr(need.cover // LAKH)} lakh")
    if need.priorities:
        parts.append(need.priorities[0].lower().replace("_", " ") + " first")
    if need.budget is not None:
        parts.append(f"under INR {templates.inr(need.budget)}")
    if "MATERNITY" in need.not_needed:
        parts.append("no maternity")
    if "MATERNITY" in need.must_haves:
        parts.append("maternity needed")
    return ", ".join(parts) or None


# FALLBACK: the compare page with whatever filters plain rules can find in the message.
def fallback_response(reason: str, masked_message: str) -> AdvisorResponse:
    """Return the fallback response with a compare URL."""
    need = parse_need(masked_message, [])
    filters: dict[str, str | int | list[str]] = {}
    pairs = [(m.relation, m.age) for m in need.members or []]
    if pairs and all(age is not None for _, age in pairs) and family_supported(pairs):
        filters["members"] = ",".join(f"{relation}:{age}" for relation, age in pairs)
    if need.cover in OFFERED_COVERS:
        filters["cover"] = need.cover
    chips = [FILTER_BY_PRIORITY[p] for p in need.priorities if p in FILTER_BY_PRIORITY]
    chips += ["maternity"] if "MATERNITY" in need.must_haves else []
    if chips:
        filters["filter"] = chips
    query = {
        key: ",".join(value) if isinstance(value, list) else value for key, value in filters.items()
    }
    url = "/plans" + (f"?{urlencode(query, safe=',:')}" if query else "")
    return AdvisorResponse(
        mode="FALLBACK",
        message=templates.FALLBACK_MESSAGE,
        disclaimer=templates.DISCLAIMER,
        fallback=Fallback(reason=reason, compare_url=url, filters=filters),
    )
