"""Pure routing for the advisor: decide the mode before any plan is ranked (MAIN_PLAN 12a.3 step 4).

Order follows the dataset's reference advisor (data/dataset/generator/gen_ai_tests.py):
guarantee, out of scope, not in catalog, missing fields, family shape, cover, entry age.
"""

from dataclasses import dataclass, field

from app.advisor.schemas import ExtractedNeed
from app.pricing.public import MemberAge

OFFERED_COVERS = (500000, 1000000, 2000000)  # brief: online quotes at 5, 10 or 20 lakh
ADULT_RELATIONS = {"self", "spouse"}
CHILD_RELATIONS = {"son", "daughter"}
MAX_ADULTS = 2
MAX_CHILDREN = 2
ADULT_MIN_AGE = 18  # brief SS-D2 entry ages
ADULT_MAX_AGE = 65
CHILD_MAX_AGE = 25


@dataclass
class Profile:
    """What the signed-in customer's profile tells the advisor (never name or PAN)."""

    age: int | None
    city: str | None


@dataclass
class Route:
    """The routing outcome: a final mode, or None to go on to pricing and ranking."""

    mode: str | None
    members: list[MemberAge] = field(default_factory=list)
    location: str | None = None
    missing: list[str] = field(default_factory=list)


# Plan names the customer mentioned that are not one of ours.
def unknown_plan_names(names: list[str], catalog_names: list[str]) -> list[str]:
    """Return mentioned names that do not exactly match a catalog plan."""
    known = {name.lower() for name in catalog_names}
    return [name for name in names if name.strip().lower() not in known]


# Fill the customer's own age from the profile when the message did not say it.
def resolve_members(need: ExtractedNeed, profile: Profile | None) -> list[tuple[str, int | None]]:
    """Return (relation, age) pairs with the self age taken from the profile if missing."""
    pairs = []
    for member in need.members or []:
        age = member.age
        if member.relation == "self" and age is None and profile is not None:
            age = profile.age
        pairs.append((member.relation, age))
    return pairs


# Fields still missing after the profile is applied, in asking order.
def missing_fields(pairs: list[tuple[str, int | None]], location: str | None, cover: int | None):
    """Return the names of the missing fields."""
    missing = []
    if not pairs:
        missing.append("members")
    if any(age is None for _, age in pairs):
        missing.append("ages")
    if cover is None:
        missing.append("cover")
    if not location:
        missing.append("city")
    return missing


# Only self, spouse and up to two children can be priced online.
def family_supported(pairs: list[tuple[str, int | None]]) -> bool:
    """Return True if the members form a family shape we sell."""
    adults = sum(1 for relation, _ in pairs if relation in ADULT_RELATIONS)
    children = sum(1 for relation, _ in pairs if relation in CHILD_RELATIONS)
    others = len(pairs) - adults - children
    return others == 0 and adults <= MAX_ADULTS and children <= MAX_CHILDREN


# Entry ages: adults 18 to 65, children up to 25 (brief SS-D2).
def outside_entry_age(members: list[MemberAge]) -> bool:
    """Return True if any member is outside the entry ages."""
    for member in members:
        is_adult = member.relation in ADULT_RELATIONS
        if is_adult and not ADULT_MIN_AGE <= member.age <= ADULT_MAX_AGE:
            return True
        if not is_adult and member.age > CHILD_MAX_AGE:
            return True
    return False


# Decide the mode from the extracted need; None means "price and rank".
def route(need: ExtractedNeed, profile: Profile | None, catalog_names: list[str]) -> Route:
    """Return the route for this request."""
    if need.intent == "guarantee":
        return Route("NO_GUARANTEE")
    if need.intent == "out_of_scope":
        return Route("OUT_OF_SCOPE")
    unknown = unknown_plan_names(need.mentioned_plan_names, catalog_names)
    if need.intent == "unsupported_product" or unknown:
        return Route("NOT_IN_CATALOG")
    pairs = resolve_members(need, profile)
    location = need.city or need.pin_code or (profile.city if profile else None)
    missing = missing_fields(pairs, location, need.cover)
    if missing:
        return Route("CLARIFY", location=location, missing=missing)
    if not family_supported(pairs):
        return Route("FAMILY_NOT_SUPPORTED", location=location)
    members = [MemberAge(relation, age) for relation, age in pairs]
    if need.cover not in OFFERED_COVERS:
        return Route("COVER_NOT_AVAILABLE", members, location)
    if outside_entry_age(members):
        return Route("UNDERWRITING_ENTRY_AGE", members, location)
    return Route(None, members, location)
