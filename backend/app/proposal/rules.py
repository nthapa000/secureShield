"""Pure underwriting rules (MAIN_PLAN 12.2, brief SS-D2): no database, no network."""

from dataclasses import dataclass, field
from datetime import date

ADULT_MIN_AGE = 18  # brief SS-D2: adults 18 to 65 completed years
ADULT_MAX_AGE = 65
CHILD_MIN_DAYS = 91  # brief SS-D2: children from 91 days to 25 years
CHILD_MAX_AGE = 25
TESTS_COVER_LIMIT = 2_000_000  # brief SS-D2: cover above 20 lakh needs medical tests
SERIOUS_CONDITIONS = {"CANCER", "HEART_DISEASE", "KIDNEY_DISEASE", "HIV"}
SERIOUS_LOOKBACK_YEARS = 5
RULES_VERSION = "UW-2026.1"
ADULT_RELATIONS = {"self", "spouse"}
CONDITION_NAMES = {
    "HYPERTENSION": "hypertension",
    "DIABETES": "diabetes",
    "ASTHMA": "asthma",
    "THYROID": "a thyroid condition",
    "CANCER": "cancer",
    "HEART_DISEASE": "heart disease",
    "KIDNEY_DISEASE": "kidney disease",
    "HIV": "HIV",
    "OTHER": "a declared condition",
}
# Stronger outcome wins when combining rules.
STATUS_RANK = {"ACCEPTED": 0, "REFERRED": 1, "DECLINED": 2}
# Proposal states and the moves allowed between them (MAIN_PLAN 12.7). Created in one of the
# three; only an underwriter (COULD) moves REFERRED on.
ALLOWED_MOVES = {"REFERRED": {"ACCEPTED", "DECLINED"}, "ACCEPTED": set(), "DECLINED": set()}


@dataclass
class Condition:
    """A declared health condition."""

    code: str
    since_year: int


@dataclass
class Applicant:
    """One person on the proposal."""

    relation: str
    full_name: str
    dob: date
    condition: Condition | None = None


@dataclass
class RuleOutcome:
    """The result of one rule for one member (or the whole proposal)."""

    rule: str
    status: str
    passed: bool
    member: str | None
    message: str


@dataclass
class UnderwritingResult:
    """Final status, the rules that fired (reasons) and every check made."""

    status: str
    reasons: list[RuleOutcome] = field(default_factory=list)
    checks: list[RuleOutcome] = field(default_factory=list)


@dataclass
class UnderwritingNote:
    """A plain-language underwriting hint shown with advisor results."""

    status: str
    message: str


# Completed years on a date (birthday not reached yet means one less).
def age_on(dob: date, on: date) -> int:
    """Return the age in completed years."""
    return on.year - dob.year - ((on.month, on.day) < (dob.month, dob.day))


# ADULT_ENTRY_AGE / CHILD_ENTRY_AGE for one member.
def entry_age_rule(person: Applicant, today: date) -> RuleOutcome:
    """Check the member's entry age."""
    age = age_on(person.dob, today)
    if person.relation in ADULT_RELATIONS:
        ok = ADULT_MIN_AGE <= age <= ADULT_MAX_AGE
        text = f"{person.full_name} is {age}; adult entry age is 18 to 65."
        return RuleOutcome(
            "ADULT_ENTRY_AGE", "ACCEPTED" if ok else "DECLINED", ok, person.full_name, text
        )
    days = (today - person.dob).days
    ok = days >= CHILD_MIN_DAYS and age <= CHILD_MAX_AGE
    shown = f"{days} days" if age < 1 else f"{age} years"
    text = f"{person.full_name} is {shown}; child entry age is 91 days to 25 years."
    return RuleOutcome(
        "CHILD_ENTRY_AGE", "ACCEPTED" if ok else "DECLINED", ok, person.full_name, text
    )


# SERIOUS_CONDITION (referred) or OTHER_CONDITION (accepted, standard wait, no loading).
def condition_rule(person: Applicant, today: date) -> RuleOutcome | None:
    """Check a declared condition; None when the member declared none."""
    condition = person.condition
    if condition is None:
        return None
    name = CONDITION_NAMES.get(condition.code, "a declared condition")
    recent = condition.since_year >= today.year - SERIOUS_LOOKBACK_YEARS
    if condition.code in SERIOUS_CONDITIONS and recent:
        text = f"{person.full_name}: {name} in the last 5 years needs an underwriter's review."
        return RuleOutcome("SERIOUS_CONDITION", "REFERRED", False, person.full_name, text)
    text = (
        f"{person.full_name}: {name} is accepted with the plan's standard waiting period "
        "and no extra premium."
    )
    return RuleOutcome("OTHER_CONDITION", "ACCEPTED", True, person.full_name, text)


# COVER_NEEDS_TESTS for the whole proposal.
def cover_rule(cover: int) -> RuleOutcome:
    """Refer covers above 20 lakh for medical tests."""
    ok = cover <= TESTS_COVER_LIMIT
    text = "Cover is within 20 lakh." if ok else "Cover above 20 lakh needs medical tests."
    return RuleOutcome("COVER_NEEDS_TESTS", "ACCEPTED" if ok else "REFERRED", ok, None, text)


# DECLINED beats REFERRED beats ACCEPTED.
def combine(outcomes: list[RuleOutcome]) -> str:
    """Return the strongest status among the outcomes."""
    return max((o.status for o in outcomes), key=STATUS_RANK.__getitem__, default="ACCEPTED")


# Run every rule; reasons are the rules that fired (not plain passes), checks are all of them.
def underwrite(people: list[Applicant], cover: int, today: date) -> UnderwritingResult:
    """Return the underwriting result for a proposal."""
    checks = [entry_age_rule(person, today) for person in people]
    checks += [o for o in (condition_rule(person, today) for person in people) if o is not None]
    checks.append(cover_rule(cover))
    reasons = [o for o in checks if not o.passed or o.rule == "OTHER_CONDITION"]
    return UnderwritingResult(combine(checks), reasons, checks)


# Hints for the advisor before any proposal exists (no diagnosis, no decision).
def screen_need(
    ages: list[tuple[str, int]], cover: int, mentions_serious_condition: bool
) -> list[UnderwritingNote]:
    """Return underwriting notes for relation and age pairs."""
    notes = []
    for relation, age in ages:
        adult = relation in ADULT_RELATIONS
        if (adult and not ADULT_MIN_AGE <= age <= ADULT_MAX_AGE) or (
            not adult and age > CHILD_MAX_AGE
        ):
            notes.append(
                UnderwritingNote(
                    "DECLINED",
                    "A member is outside the entry ages (adults 18 to 65, children 91 days to "
                    "25 years); a proposal may be declined by underwriting.",
                )
            )
            break
    if cover > TESTS_COVER_LIMIT:
        notes.append(
            UnderwritingNote("REFERRED", "Cover above 20 lakh may be referred for medical tests.")
        )
    if mentions_serious_condition:
        notes.append(
            UnderwritingNote(
                "REFERRED",
                "A serious condition declared in the last 5 years may be referred to an "
                "underwriter. This is not a diagnosis or a decision.",
            )
        )
    return notes
