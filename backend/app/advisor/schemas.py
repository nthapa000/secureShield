"""Advisor models: the extraction schema and the API contract (MAIN_PLAN 12a.3). Owner: Track B."""

from typing import Literal

from pydantic import BaseModel, Field

from app.shared.api_model import ApiModel

MAX_ADVISOR_CHARS = 1000  # brief: AI-A input cap

Relation = Literal["self", "spouse", "son", "daughter", "parent", "unknown"]
Priority = Literal[
    "SHORT_WAIT",
    "NO_COPAY",
    "LOW_PREMIUM",
    "LARGE_NETWORK",
    "HIGHEST_CSR",
    "ANY_ROOM",
    "RESTORATION",
    "MATERNITY",
]
Intent = Literal["recommend", "guarantee", "unsupported_product", "out_of_scope", "other"]
Mode = Literal[
    "RECOMMEND",
    "CLARIFY",
    "NO_MATCH",
    "NO_GUARANTEE",
    "NOT_IN_CATALOG",
    "NOT_RATED",
    "COVER_NOT_AVAILABLE",
    "FAMILY_NOT_SUPPORTED",
    "UNDERWRITING_ENTRY_AGE",
    "OUT_OF_SCOPE",
    "FALLBACK",
]


# ---- What the model returns (snake_case, never shown to the customer as is) ----


class MemberGuess(BaseModel):
    """One member the customer mentioned; age is None when not stated."""

    relation: Relation
    age: int | None = Field(default=None, ge=0, le=120)


class ExtractedNeed(BaseModel):
    """The customer's need as extracted by the small model; code checks every field.

    cover is any amount the customer said (code decides if it is offered), so
    "1 crore" can be answered with COVER_NOT_AVAILABLE instead of a guess.
    """

    members: list[MemberGuess] | None = None
    city: str | None = Field(default=None, max_length=60)
    pin_code: str | None = Field(default=None, pattern=r"^[1-9][0-9]{5}$")
    cover: int | None = Field(default=None, ge=0)
    budget: int | None = Field(default=None, ge=0)
    priorities: list[Priority] = []
    must_haves: list[Literal["MATERNITY", "NO_COPAY", "ANY_ROOM"]] = []
    not_needed: list[Literal["MATERNITY", "OPD"]] = []
    accepts_copay: bool = False
    mentioned_plan_names: list[str] = []
    mentions_serious_condition: bool = False
    intent: Intent = "other"


class PlanReason(BaseModel):
    """One model-written reason for a recommended plan."""

    plan_id: str
    reason: str = Field(max_length=300)


class PlanReasons(BaseModel):
    """Output of write_reasons: one reason per recommended plan id."""

    reasons: list[PlanReason]


# ---- API contract (camelCase JSON) ----


class AdvisorRequest(ApiModel):
    """POST /api/ai/advisor body (length is checked by the gateway: 413 INPUT_TOO_LONG)."""

    message: str = Field(min_length=1)
    session_id: str | None = Field(default=None, max_length=64)


class Recommendation(ApiModel):
    """One ranked plan; the premium always comes from the pricing engine."""

    plan_id: str
    insurer: str
    plan_name: str
    annual_premium: int
    reason: str
    within_budget: bool
    above_budget_by: int
    flags: list[str] = []


class ExcludedPlan(ApiModel):
    """A plan left out and why (written by code)."""

    plan_id: str
    plan_name: str
    why: str


class Fallback(ApiModel):
    """Where to go when the model is not available."""

    reason: str
    compare_url: str
    filters: dict[str, str | int | list[str]]


class AdvisorResponse(ApiModel):
    """POST /api/ai/advisor response: the brief contract plus mode, message, notes, fallback."""

    mode: Mode
    interpreted_requirement: str | None = None
    members: list[int] = []
    cover_amount: int | None = None
    budget: int | None = None
    recommendations: list[Recommendation] = []
    excluded_plans: list[ExcludedPlan] = []
    clarifying_question: str | None = None
    message: str | None = None
    notes: list[str] = []
    disclaimer: str
    fallback: Fallback | None = None
