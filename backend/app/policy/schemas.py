"""Request and response models for payments and policies (MAIN_PLAN 9.2); camelCase JSON."""

from datetime import date
from typing import Literal
from uuid import UUID

from pydantic import Field, model_validator

from app.shared.api_model import ApiModel


class PaymentRequest(ApiModel):
    """POST /api/payments body; exactly the detail for the chosen method is required."""

    proposal_id: UUID
    method: Literal["UPI", "CARD", "NETBANKING"]
    upi_id: str | None = Field(default=None, pattern=r"^[\w.\-]{2,64}@[A-Za-z]{2,32}$")
    card_number: str | None = Field(default=None, pattern=r"^[0-9]{16}$")
    bank: str | None = Field(default=None, pattern=r"^[A-Z_]{2,20}$")

    # The detail the chosen method needs must be present.
    @model_validator(mode="after")
    def detail_for_method(self) -> "PaymentRequest":
        """Check the method's detail field is filled in."""
        needed = {"UPI": self.upi_id, "CARD": self.card_number, "NETBANKING": self.bank}
        if not needed[self.method]:
            raise ValueError(f"Payment details for {self.method} are required.")
        return self

    # The one detail string the sandbox looks at.
    def detail(self) -> str:
        """Return the UPI id, card number or bank code."""
        return {"UPI": self.upi_id, "CARD": self.card_number, "NETBANKING": self.bank}[
            self.method
        ] or ""


class IssuedPolicyOut(ApiModel):
    """The policy summary returned with a successful payment."""

    policy_no: str
    start_date: date
    end_date: date
    free_look_end: date


class PaymentOut(ApiModel):
    """Payment result; the same body is replayed for the same Idempotency-Key."""

    payment_id: UUID
    status: Literal["SUCCEEDED", "FAILED"]
    amount: int
    method: str
    gateway_ref: str | None = None
    failure_reason: str | None = None
    policy: IssuedPolicyOut | None = None


class MemberOut(ApiModel):
    """A covered person."""

    relation: str
    full_name: str
    dob: date | None = None


class RenewalOut(ApiModel):
    """Renewal facts."""

    days_to_renewal: int
    reminder_date: date
    renew_now_available: bool
    grace_end: date


class PolicyOut(ApiModel):
    """One policy as shown on My policies and the detail page."""

    policy_no: str
    plan_id: str
    plan_name: str
    insurer: str
    cover_amount: int
    start_date: date
    end_date: date
    cover_since: date
    premium_paid: int
    members: list[MemberOut]
    status: str
    status_label: str
    free_look_end: date
    can_cancel: bool
    wording_version: str
    renewal: RenewalOut
    nominee: dict | None = None
    issued_on: date | None = None


class CancelRequest(ApiModel):
    """Optional reason for cancelling."""

    reason: str | None = Field(default=None, max_length=300)


class CancelOut(ApiModel):
    """Free-look cancellation result."""

    policy_no: str
    status: str
    cancelled_on: date
    days_in_force: int
    premium_paid: int
    risk_premium: int
    refund: int
    refund_reason: str


class RenewalQuoteOut(ApiModel):
    """A renewal quote to take through the normal proposal and payment."""

    policy_no: str
    quote_ref: str
    total_payable: int
    valid_till: date
