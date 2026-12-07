"""Request models for the claims module (MAIN_PLAN 9.2); camelCase JSON."""

from datetime import date
from typing import Literal

from pydantic import Field

from app.shared.api_model import ApiModel


class RaiseClaimRequest(ApiModel):
    """POST /api/claims body; room charges and days are optional bill details."""

    policy_no: str = Field(min_length=1, max_length=40)
    member_name: str = Field(min_length=1, max_length=120)
    hospital: str = Field(min_length=1, max_length=200)
    admission_date: date
    mode: Literal["CASHLESS", "REIMBURSEMENT"]
    cause: Literal["ILLNESS", "ACCIDENT"]
    related_to_declared_condition: bool = False
    estimate: int = Field(gt=0)
    consumables: int = Field(default=0, ge=0)
    room_charges: int = Field(default=0, ge=0)
    room_days: int = Field(default=0, ge=0)


class DecisionRequest(ApiModel):
    """POST /api/claims/{claimNo}/decision body; a reason is always required."""

    decision: Literal["APPROVE", "PARTIAL", "REJECT"]
    amount: int = Field(ge=0)
    reason: str = Field(min_length=3, max_length=1000)
