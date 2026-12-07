"""Pure premium rules (MAIN_PLAN 12.1): no database, no network. Port of the dataset engine."""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from uuid import UUID

from app.shared.money import round_half_up

ADULT_RELATIONS = {"self", "spouse"}
CHILD_RELATIONS = {"son", "daughter"}
MAX_ADULTS = 2
MAX_CHILDREN = 2
MONTHS_IN_YEAR = 12
LAKH = 100000
# Family types that have a factor in the brief's rating table (others are not rated online).
RATED_FAMILY_TYPES = {(1, 0): "1A", (2, 0): "2A", (2, 1): "2A1C", (2, 2): "2A2C"}


class NotRated(Exception):
    """The engine cannot price this request; code says why (INVALID_MEMBERS is a 422 of its own)."""

    def __init__(self, reason: str, code: str = "NOT_RATED"):
        super().__init__(reason)
        self.reason = reason
        self.code = code


@dataclass
class MemberAge:
    """One insured member: relation and age in years."""

    relation: str
    age: int


@dataclass
class AddonLine:
    """One chosen add-on and its price."""

    code: str
    name: str
    price: int


@dataclass
class PremiumBreakdown:
    """Every number of one premium (MAIN_PLAN 12.1)."""

    plan_id: str
    cover: int
    family_type: str
    eldest_age: int
    base: int
    family_factor: Decimal
    age_factor: Decimal
    plan_premium: int
    discount: int
    addons: list[AddonLine]
    addons_total: int
    tax_rate_pct: Decimal
    taxes: int
    total: int
    monthly: int
    rating_version: str
    discount_pct: Decimal = Decimal("0")


@dataclass
class PlanFacts:
    """Plan features shown on the plans and compare pages."""

    plan_id: str
    plan_name: str
    insurer: str
    room_rent: str
    copay_pct: int
    ped_wait_months: int
    restoration: str
    maternity: str
    maternity_covered: bool
    cashless_hospitals: int
    claim_settlement_pct: int
    popular: bool


@dataclass
class QuoteSnapshot:
    """A saved quote."""

    quote_ref: str
    customer_id: UUID
    plan_id: str
    cover: int
    members: list[MemberAge]
    addons: list[str]
    breakdown: PremiumBreakdown
    valid_till: date


# Count adults and children and check the family is one we can price.
def family_type(members: list[MemberAge]) -> str:
    """Return 1A, 2A, 2A1C or 2A2C; raise NotRated when the shape has no factor."""
    adults = sum(1 for m in members if m.relation in ADULT_RELATIONS)
    children = sum(1 for m in members if m.relation in CHILD_RELATIONS)
    if adults == 0:
        raise NotRated("At least one adult is required.", "INVALID_MEMBERS")
    if adults > MAX_ADULTS or children > MAX_CHILDREN:
        raise NotRated("At most 2 adults and 2 children can be covered.", "INVALID_MEMBERS")
    family = RATED_FAMILY_TYPES.get((adults, children))
    if family is None:
        raise NotRated(
            "This family type is not rated online. Please ask for an underwriter quote.",
            "FAMILY_TYPE_NOT_RATED",
        )
    return family


# The eldest member's age drives the age band (a child can be the eldest).
def eldest_age(members: list[MemberAge]) -> int:
    """Return the highest age among the members."""
    return max(member.age for member in members)


# Find the band factor for an age; bands stop at 50 so older ages are not rated.
def age_factor_for(bands: list[tuple[int, int, Decimal]], age: int) -> Decimal:
    """Return the factor of the band that holds age, or raise NotRated."""
    for min_age, max_age, factor in bands:
        if min_age <= age <= max_age:
            return factor
    raise NotRated(
        f"Eldest member aged {age} is above the online age bands (up to 50).", "AGE_BAND_NOT_RATED"
    )


# The one premium formula: round half up once per money line.
def compute_breakdown(
    plan_id: str,
    cover: int,
    base: int,
    family: str,
    family_factor: Decimal,
    eldest: int,
    age_factor: Decimal,
    discount_pct: Decimal,
    addons: list[AddonLine],
    tax_rate_pct: Decimal,
    rating_version: str,
) -> PremiumBreakdown:
    """Compute plan premium, discount, add-ons, taxes, total and monthly equivalent."""
    plan_premium = round_half_up(Decimal(base) * family_factor * age_factor)
    discount = round_half_up(Decimal(plan_premium) * discount_pct / 100)
    addons_total = sum(line.price for line in addons)
    before_tax = plan_premium - discount + addons_total
    taxes = round_half_up(Decimal(before_tax) * tax_rate_pct / 100)
    total = before_tax + taxes
    return PremiumBreakdown(
        plan_id=plan_id,
        cover=cover,
        family_type=family,
        eldest_age=eldest,
        base=base,
        family_factor=family_factor,
        age_factor=age_factor,
        plan_premium=plan_premium,
        discount=discount,
        addons=addons,
        addons_total=addons_total,
        tax_rate_pct=tax_rate_pct,
        taxes=taxes,
        total=total,
        monthly=round_half_up(Decimal(total) / MONTHS_IN_YEAR),
        rating_version=rating_version,
        discount_pct=discount_pct,
    )


# Quote reference such as BG-FS-10L-2026-0001.
def quote_ref(plan_id: str, cover: int, year: int, sequence: int) -> str:
    """Build the human quote reference."""
    return f"{plan_id}-{cover // LAKH}L-{year}-{sequence:04d}"
