"""Pricing request and response models (MAIN_PLAN 9.2, camelCase JSON)."""

from pydantic import Field

from app.pricing.rules import PlanFacts, PremiumBreakdown
from app.shared.api_model import ApiModel


class MemberIn(ApiModel):
    """One member in a quote request."""

    relation: str = Field(pattern="^(self|spouse|son|daughter)$")
    age: int = Field(ge=0, le=120)


class QuoteRequest(ApiModel):
    """Body of quote preview and quote save."""

    plan_id: str
    cover_amount: int
    members: list[MemberIn]
    addons: list[str] = []


class AddonOut(ApiModel):
    """An add-on line of a breakdown."""

    code: str
    name: str
    price: int


class BreakdownOut(ApiModel):
    """Full breakdown; factors and percentages are strings so no float reaches JSON."""

    plan_id: str
    cover_amount: int
    family_type: str
    eldest_age: int
    base_premium: int
    family_factor: str
    age_factor: str
    plan_premium: int
    discount_pct: str
    discount: int
    addons: list[AddonOut]
    addons_total: int
    tax_rate_pct: str
    taxes: int
    total_payable: int
    monthly_equivalent: int
    rating_version: str


class SavedQuoteOut(BreakdownOut):
    """A breakdown plus its reference and validity."""

    quote_ref: str
    valid_till: str
    expired: bool = False


class FeaturesOut(ApiModel):
    """The seven plan features of the compare table."""

    room_rent: str
    copay_pct: int
    ped_wait_months: int
    restoration: str
    maternity: str
    cashless_hospitals: int
    claim_settlement_pct: int


class PlanItemOut(ApiModel):
    """One plan on the plans and compare pages."""

    plan_id: str
    plan_name: str
    insurer: str
    popular: bool
    annual_premium: int | None
    rated: bool
    not_rated_reason: str | None
    features: FeaturesOut


# Shape a PremiumBreakdown for JSON.
def breakdown_out(b: PremiumBreakdown) -> dict:
    """Return the BreakdownOut fields for a breakdown."""
    return BreakdownOut(
        plan_id=b.plan_id,
        cover_amount=b.cover,
        family_type=b.family_type,
        eldest_age=b.eldest_age,
        base_premium=b.base,
        family_factor=str(b.family_factor),
        age_factor=str(b.age_factor),
        plan_premium=b.plan_premium,
        discount_pct=f"{b.discount_pct:.2f}",
        discount=b.discount,
        addons=[AddonOut(code=a.code, name=a.name, price=a.price) for a in b.addons],
        addons_total=b.addons_total,
        tax_rate_pct=f"{b.tax_rate_pct:.2f}",
        taxes=b.taxes,
        total_payable=b.total,
        monthly_equivalent=b.monthly,
        rating_version=b.rating_version,
    ).model_dump(by_alias=True)


# Shape one plan (with its premium when rated) for the plans and compare pages.
def plan_item(
    plan: PlanFacts, breakdown: PremiumBreakdown | None, reason: str | None
) -> PlanItemOut:
    """Build one plan item."""
    return PlanItemOut(
        plan_id=plan.plan_id,
        plan_name=plan.plan_name,
        insurer=plan.insurer,
        popular=plan.popular,
        annual_premium=breakdown.plan_premium if breakdown else None,
        rated=breakdown is not None,
        not_rated_reason=reason,
        features=FeaturesOut(
            room_rent=plan.room_rent,
            copay_pct=plan.copay_pct,
            ped_wait_months=plan.ped_wait_months,
            restoration=plan.restoration,
            maternity=plan.maternity,
            cashless_hospitals=plan.cashless_hospitals,
            claim_settlement_pct=plan.claim_settlement_pct,
        ),
    )
