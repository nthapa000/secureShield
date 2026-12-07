"""Request and response models for proposals (MAIN_PLAN 9.2); camelCase JSON."""

from datetime import date
from typing import Literal
from uuid import UUID

from pydantic import Field

from app.shared.api_model import ApiModel

ConditionCode = Literal[
    "HYPERTENSION",
    "DIABETES",
    "ASTHMA",
    "THYROID",
    "CANCER",
    "HEART_DISEASE",
    "KIDNEY_DISEASE",
    "HIV",
    "OTHER",
]
NAME_PATTERN = r"^[A-Za-z][A-Za-z .'-]{1,79}$"  # plain names only: no markup reaches the page


class ConditionIn(ApiModel):
    """A declared health condition."""

    code: ConditionCode
    details: str = Field(default="", max_length=300)
    since_year: int = Field(ge=1900, le=2100)


class MemberIn(ApiModel):
    """One person on the proposal; age comes from dob, never from the client."""

    relation: Literal["self", "spouse", "son", "daughter"]
    full_name: str = Field(pattern=NAME_PATTERN)
    dob: date
    condition: ConditionIn | None = None


class NomineeIn(ApiModel):
    """The single nominee, who gets the whole benefit."""

    name: str = Field(pattern=NAME_PATTERN)
    relationship: Literal["SPOUSE", "SON", "DAUGHTER", "FATHER", "MOTHER", "SIBLING", "OTHER"]
    share_pct: Literal[100]


class AddressIn(ApiModel):
    """Postal address."""

    line1: str = Field(min_length=3, max_length=120)
    city: str = Field(min_length=2, max_length=60)
    pin_code: str = Field(pattern=r"^[1-9][0-9]{5}$")


class DeclarationsIn(ApiModel):
    """Both ticks are required (422 otherwise)."""

    info_true: Literal[True]
    wording_read: Literal[True]


class ProposalRequest(ApiModel):
    """POST /api/proposals body."""

    quote_ref: str = Field(max_length=40)
    members: list[MemberIn] = Field(min_length=1, max_length=4)
    nominee: NomineeIn
    address: AddressIn
    declarations: DeclarationsIn
    renewal_of_policy_no: str | None = Field(default=None, max_length=30)


class ReasonOut(ApiModel):
    """A rule that fired."""

    rule: str
    member: str | None
    message: str


class CheckOut(ApiModel):
    """A rule that was checked."""

    rule: str
    passed: bool
    message: str


class ProposalOut(ApiModel):
    """Proposal response: the underwriting result and whether payment may start."""

    proposal_id: UUID
    status: str
    reasons: list[ReasonOut]
    checks: list[CheckOut]
    can_pay: bool
    total_payable: int
    quote_ref: str
    plan_id: str
    cover_amount: int


class UnderwriterDecisionIn(ApiModel):
    """COULD: an underwriter accepts or declines a referred proposal."""

    decision: Literal["ACCEPTED", "DECLINED"]
    note: str = Field(min_length=3, max_length=300)
