"""Advisor models: what the extraction step returns (MAIN_PLAN 12a.3). Owner: Track B."""

from typing import Literal

from pydantic import BaseModel


class MemberGuess(BaseModel):
    """One member the customer mentioned."""

    relation: Literal["self", "spouse", "son", "daughter", "unknown"]
    age: int | None = None


class ExtractedNeed(BaseModel):
    """The customer's need as extracted by the small model; code checks every field."""

    members: list[MemberGuess] | None = None
    city: str | None = None
    pin_code: str | None = None
    cover: Literal[500000, 1000000, 2000000] | None = None
    budget: int | None = None
    priorities: list[
        Literal[
            "SHORT_WAIT", "NO_COPAY", "LOW_PREMIUM", "LARGE_NETWORK", "RESTORATION", "MATERNITY"
        ]
    ] = []
    must_haves: list[Literal["MATERNITY", "NO_COPAY", "ANY_ROOM"]] = []
    not_needed: list[Literal["MATERNITY", "OPD"]] = []
    accepts_copay: bool = False
    mentioned_plan_names: list[str] = []
    mentions_serious_condition: bool = False
    intent: Literal["recommend", "guarantee", "other"] = "other"
