"""Pure filter and rank for the advisor (MAIN_PLAN 12a.3 step 5). No database, no network.

Matches the dataset's reference advisor so the eval checks the same rules:
drop plans missing a must-have, drop co-pay plans unless they suit the priority,
sort by the first priority (tie: lower premium), within budget first, at most 3 plans.
"""

from dataclasses import dataclass, field

from app.advisor.schemas import ExtractedNeed
from app.advisor.templates import inr
from app.pricing.public import PlanFacts, PremiumBreakdown

MAX_RECOMMENDATIONS = 3
MONTHS_IN_YEAR = 12
LAKH = 100000
ROOM_RANK = {"Any room": 0, "Single private room": 1}  # anything else (a cap) ranks 2
RESTORATION_RANK = {"Unlimited": 0, "Once a year": 1}  # "None" ranks 2
LOW_RANK = 2
# Priorities that never exclude co-pay plans on their own (dataset rule).
COPAY_NEUTRAL_PRIORITIES = {"LOW_PREMIUM", None}


@dataclass
class Ranked:
    """One candidate plan with its engine premium."""

    plan: PlanFacts
    premium: int


@dataclass
class Shortlist:
    """The ranking result: mode, plans to show, plans left out and the budget split."""

    mode: str
    recommendations: list[Ranked] = field(default_factory=list)
    excluded: list[tuple[PlanFacts, str]] = field(default_factory=list)
    not_rated_reason: str | None = None


# Sort key for a plan under the first priority; premium breaks ties.
def sort_key(priority: str | None, item: Ranked) -> tuple:
    """Return the sort key used to rank candidates."""
    plan = item.plan
    keys = {
        "SHORT_WAIT": (plan.ped_wait_months, item.premium),
        "LARGE_NETWORK": (-plan.cashless_hospitals, item.premium),
        "HIGHEST_CSR": (-plan.claim_settlement_pct, item.premium),
        "ANY_ROOM": (ROOM_RANK.get(plan.room_rent, LOW_RANK), item.premium),
        "RESTORATION": (RESTORATION_RANK.get(plan.restoration, LOW_RANK), item.premium),
    }
    return keys.get(priority, (item.premium,))


# Why a priced plan is left out, or None when it stays a candidate.
def exclusion_reason(need: ExtractedNeed, priority: str | None, plan: PlanFacts) -> str | None:
    """Apply must-haves and the co-pay rule; return the plain reason or None."""
    if "MATERNITY" in need.must_haves and not plan.maternity_covered:
        return "No maternity cover"
    if not plan.copay_pct:
        return None
    wants_no_copay = priority == "NO_COPAY" or "NO_COPAY" in need.must_haves
    copay_unsuitable = priority not in COPAY_NEUTRAL_PRIORITIES and not need.accepts_copay
    if not (wants_no_copay or copay_unsuitable):
        return None
    why = f"{plan.copay_pct}% co-payment"
    if priority == "SHORT_WAIT":
        why += f", {plan.ped_wait_months // MONTHS_IN_YEAR}-year waiting period"
    return why


# Filter, rank and split by budget; the premium is always the engine's plan premium.
def shortlist(
    need: ExtractedNeed,
    catalog: list[PlanFacts],
    priced: list[tuple[PlanFacts, PremiumBreakdown | None, str | None]],
) -> Shortlist:
    """Return the shortlist for a need whose members and cover are already valid."""
    priority = need.priorities[0] if need.priorities else None
    offered = {plan.plan_id for plan, _, _ in priced}
    excluded = [
        (plan, f"Not offered at INR {need.cover // LAKH} lakh")
        for plan in catalog
        if plan.plan_id not in offered
    ]
    candidates = []
    for plan, breakdown, not_rated in priced:
        if breakdown is None:
            return Shortlist("NOT_RATED", not_rated_reason=not_rated)
        why = exclusion_reason(need, priority, plan)
        if why:
            excluded.append((plan, why))
        else:
            candidates.append(Ranked(plan, breakdown.plan_premium))
    return split_by_budget(need.budget, priority, candidates, excluded)


# Within-budget plans first (by priority), then the closest above budget; at most 3.
def split_by_budget(
    budget: int | None,
    priority: str | None,
    candidates: list[Ranked],
    excluded: list[tuple[PlanFacts, str]],
) -> Shortlist:
    """Order the candidates and pick the mode."""
    candidates.sort(key=lambda item: sort_key(priority, item))
    within = [item for item in candidates if budget is None or item.premium <= budget]
    above = sorted(
        (item for item in candidates if budget is not None and item.premium > budget),
        key=lambda item: item.premium,
    )
    ordered = within + above
    for item in ordered[MAX_RECOMMENDATIONS:]:
        excluded.append((item.plan, "Lower ranked for the stated priority"))
    if not candidates:
        return Shortlist("NO_MATCH", [], excluded)
    mode = "NO_MATCH" if budget is not None and not within else "RECOMMEND"
    return Shortlist(mode, ordered[:MAX_RECOMMENDATIONS], excluded)


# The facts a reason may use: every number here is allowed in that plan's reason (OUT-3).
def plan_facts(item: Ranked, budget: int | None) -> dict:
    """Return the facts of one recommended plan for the reason writer and the guard."""
    plan = item.plan
    above_by = max(0, item.premium - budget) if budget is not None else 0
    return {
        "plan_id": plan.plan_id,
        "plan_name": plan.plan_name,
        "annual_premium": inr(item.premium),
        "within_budget": above_by == 0,
        "above_budget_by": inr(above_by),
        "waiting_period_years": plan.ped_wait_months // MONTHS_IN_YEAR,
        "waiting_period_months": plan.ped_wait_months,
        "copay_pct": plan.copay_pct,
        "cashless_hospitals": inr(plan.cashless_hospitals),
        "claim_settlement_pct": plan.claim_settlement_pct,
        "room_rent": plan.room_rent,
        "restoration": plan.restoration,
        "maternity": plan.maternity,
    }


# Code-written reason from facts; used when the model is off, fails or breaks a guard.
def template_reason(item: Ranked, priority: str | None, budget: int | None) -> str:
    """Return a short factual reason for one plan."""
    plan = item.plan
    lead = {
        "SHORT_WAIT": f"{plan.ped_wait_months // MONTHS_IN_YEAR}-year waiting period "
        "for existing conditions",
        "LARGE_NETWORK": f"{inr(plan.cashless_hospitals)} cashless hospitals",
        "HIGHEST_CSR": f"{plan.claim_settlement_pct}% claims settled",
        "ANY_ROOM": f"room rent: {plan.room_rent}",
        "RESTORATION": f"restoration: {plan.restoration}",
        "NO_COPAY": "no co-payment",
        "MATERNITY": f"maternity: {plan.maternity}",
    }.get(priority, f"premium INR {inr(item.premium)}")
    if budget is None:
        return lead[0].upper() + lead[1:] + "."
    fit = "within budget" if item.premium <= budget else "above budget"
    return f"{lead[0].upper() + lead[1:]}; {fit}."
