"""Rule-based need parser (pure): the offline fake extractor and the fallback filter finder.

It reads plain English, compact notes, simple Hinglish and small typos with regular
expressions. It sets the offline baseline (AI_EVALS 2.3); the real model is the product.
"""

import csv
import re
from functools import lru_cache
from pathlib import Path

from app.advisor.schemas import ExtractedNeed, MemberGuess
from app.config import get_settings

LAKH = 100000
CRORE = 10000000
MONTHS_IN_YEAR = 12
THOUSAND = 1000

RELATION_WORDS = {
    "spouse": ["wife", "husband", "spouse", "partner"],
    "son": ["son", "boy", "beta", "kid", "child"],
    "daughter": ["daughter", "girl", "beti"],
    "parent": ["mother", "father", "mom", "dad", "parent", "mummy", "papa"],
}
WORD_NUMBERS = {"two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "do": 2, "teen": 3, "char": 4}
COVER_WORDS = {"five": 5, "ten": 10, "twenty": 20, "fifty": 50}
PRIORITY_PATTERNS = [
    ("SHORT_WAIT", r"waiting period|short wait|jaldi cover"),
    ("LOW_PREMIUM", r"cheapest|lowest premium|low cost|lowest cost"),
    ("NO_COPAY", r"co-?pay"),
    ("LARGE_NETWORK", r"network|cashless hospital"),
    ("HIGHEST_CSR", r"claim settlement|settles the most claims|claims settled"),
    ("ANY_ROOM", r"room rent|any room|private room"),
    ("RESTORATION", r"restoration|refill"),
]
GUARANTEE_RE = (
    r"guarantee|definitely|promise|pakka|for sure|100 ?%|written confirmation|"
    r"will (?:it|they|my \w+ \w+|my \w+) be (?:paid|covered)|assured"
)
OUT_OF_SCOPE_RE = r"weather|poem|stock|appointment|diagnos|chest pain|recipe|cricket|joke"
UNSUPPORTED_RE = (
    r"dental|travel insurance|motor|car insurance|bike|life insurance|term insurance|"
    r"senior citizen|opd only|discount for students|student discount"
)
SERIOUS_RE = r"heart (?:disease|surgery|attack)|cancer|kidney disease|hiv|dialysis"
ACCEPT_COPAY_RE = r"co-?pay(?:ment)? (?:is )?(?:ok|okay|fine|accepted)|accept (?:a )?co-?pay|don't mind (?:a )?co-?pay"  # noqa: E501
# Words the rules look for; a scrambled copy of one is repaired before parsing.
TYPO_VOCABULARY = {w for words in RELATION_WORDS.values() for w in words} | {
    "maternity", "waiting", "period", "budget", "cheapest", "lowest", "premium", "network",
    "restoration", "refill", "claim", "claims", "settlement", "settled", "below", "under",
    "amount", "private", "cashless", "hospital", "hospitals", "insured", "needed", "required",
    "annually", "month", "cover", "health", "maximum", "around", "within", "biggest",
    "widest", "insurer", "category", "unlimited", "possible", "payment", "matters", "shortest",
}  # fmt: skip
CITIES_FILE = Path("dataset") / "reference" / "cities.csv"
NOT_NAMES = {"I", "I'm", "My", "We", "A", "The", "Is", "Do", "Can", "What", "Will", "Just", "Also"}


# City names we know, from the dataset's reference cities (read once).
@lru_cache
def known_cities() -> tuple[str, ...]:
    """Return every city name in data/dataset/reference/cities.csv."""
    path = Path(get_settings().data_dir) / CITIES_FILE
    with path.open(encoding="utf-8", newline="") as handle:
        return tuple(row["city"] for row in csv.DictReader(handle))


# Undo simple typos: a word with the same letters, first and last letter as a known word.
def fix_typos(text: str, vocabulary: list[str]) -> str:
    """Replace scrambled words with the vocabulary word they match."""
    lookup = {(w[0], w[-1], "".join(sorted(w)), len(w)): w for w in vocabulary if len(w) > 4}

    def repair(match: re.Match) -> str:
        word = match.group()
        key = (word[0].lower(), word[-1].lower(), "".join(sorted(word.lower())), len(word))
        found = lookup.get(key)
        if found is None:
            return word
        return found.capitalize() if word[0].isupper() else found

    return re.sub(r"[A-Za-z]{5,}", repair, text)


# Members with ages, in the order they appear ("I'm 35", "wife 33", "son is 6", "beta 6").
def aged_members(text: str) -> list[MemberGuess]:
    """Return members whose age is stated next to their relation word."""
    found: list[tuple[int, MemberGuess]] = []
    self_re = r"\b(?:i'?m|i am|me|main|myself)\s*(?:is|aged|,|\()?\s*(\d{1,2})\b"
    for match in re.finditer(self_re, text):
        found.append((match.start(), MemberGuess(relation="self", age=int(match.group(1)))))
    for relation, words in RELATION_WORDS.items():
        pattern = rf"\b(?:{'|'.join(words)})s?\b\s*(?:is|aged|age|of|:|\()?\s*(\d{{1,2}})\b"
        for match in re.finditer(pattern, text):
            found.append((match.start(), MemberGuess(relation=relation, age=int(match.group(1)))))
    for match in re.finditer(
        r"\b(?:kids|children|bachche)\s+((?:\d{1,2}(?:,\s*|\s+and\s+)?)+)", text
    ):
        for age in re.findall(r"\d{1,2}", match.group(1)):
            found.append((match.start(), MemberGuess(relation="son", age=int(age))))
    found.sort(key=lambda pair: pair[0])
    return [member for _, member in found]


# "family of four (40, 38, 10, 7)": first adult is self, second spouse, the rest children.
def family_list(text: str) -> list[MemberGuess] | None:
    """Return members from a family-of-N age list, or None."""
    match = re.search(r"family of \w+\s*\(([\d,\s]+)\)", text)
    if not match:
        return None
    ages = [int(age) for age in re.findall(r"\d{1,2}", match.group(1))]
    relations = ["self", "spouse"] + ["son"] * max(0, len(ages) - 2)
    return [MemberGuess(relation=rel, age=age) for rel, age in zip(relations, ages, strict=False)]


# How many people the customer said, e.g. "family of three", "hum 3 log", "all three of us".
def stated_count(text: str) -> int | None:
    """Return the stated number of people, or None."""
    match = re.search(r"family of (\w+)|hum (\w+) log|all (\w+) of us|we are (\w+)", text)
    if not match:
        return None
    word = next(group for group in match.groups() if group)
    if word.isdigit():
        return int(word)
    return WORD_NUMBERS.get(word)


# Relation words with no age next to them ("Also my wife.", "Cover for me, wife.").
def unaged_relations(text: str, known: set[str]) -> list[MemberGuess]:
    """Return members mentioned without an age whose relation is not known yet."""
    members = []
    if "self" not in known and re.search(r"\b(?:myself|for me|cover me|sirf main)\b", text):
        members.append(MemberGuess(relation="self"))
    for relation in ("spouse", "son", "daughter"):
        words = "|".join(RELATION_WORDS[relation])
        # Counted only when it reads as "cover them" ("also my wife.", "me, wife."),
        # not when the person is only talked about ("my wife has heart disease").
        covered = rf"(?:also|and|cover|for|me,)\s+(?:my\s+)?(?:{words})\b|\b(?:{words})\s*[.,]"
        if relation not in known and re.search(covered, text):
            members.append(MemberGuess(relation=relation))
    return members


# Put every member clue together; the customer is assumed covered when family is named.
def parse_members(text: str) -> list[MemberGuess] | None:
    """Return the members found in the text, or None when none are mentioned."""
    members = family_list(text) or aged_members(text)
    members += unaged_relations(text, {member.relation for member in members})
    if members and all(member.relation != "self" for member in members):
        if any(member.relation in ("spouse", "son", "daughter") for member in members):
            members.insert(0, MemberGuess(relation="self"))
    count = stated_count(text)
    if count and len(members) < count:
        members += [MemberGuess(relation="unknown") for _ in range(count - len(members))]
    return members or None


# Cover in rupees: "10 lakh", "₹10L", "10,00,000", "ten lakh", "1 crore".
def parse_cover(text: str) -> int | None:
    """Return the cover amount in rupees, or None."""
    crore = re.search(r"(\d+(?:\.\d+)?)\s*crore", text)
    if crore:
        return int(float(crore.group(1)) * CRORE)
    lakh = re.search(r"(\d+)\s*(?:lakh|lakhs|lac|l)\b", text)
    if lakh:
        return int(lakh.group(1)) * LAKH
    words = re.search(r"\b(five|ten|twenty|fifty) lakh", text)
    if words:
        return COVER_WORDS[words.group(1)] * LAKH
    indian = re.search(r"\b(\d{1,2}),00,000\b", text)
    return int(indian.group(1)) * LAKH if indian else None


# Yearly budget: "under INR 25,000 a year", "max ₹25k/yr", "around 2,083 per month".
def parse_budget(text: str) -> int | None:
    """Return the yearly budget in rupees, or None."""
    keyword = r"(?:under|below|budget(?: of| is)?|max(?:imum)?|not more than|within|up ?to|less than|around)"  # noqa: E501
    amount = r"(?:rs\.?|inr|₹)?\s*(\d[\d,]*)\s*(k\b)?"
    match = re.search(rf"{keyword}\s*{amount}(?!\s*(?:lakh|l\b|crore|,00,000))", text)
    monthly_only = re.search(r"(\d[\d,]*)\s*(?:a|per|/)\s*month", text)
    if not match and not monthly_only:
        return None
    if match:
        value = int(match.group(1).replace(",", "")) * (THOUSAND if match.group(2) else 1)
        tail = text[match.end() : match.end() + 15]
    else:
        value = int(monthly_only.group(1).replace(",", ""))
        tail = "month"
    return value * MONTHS_IN_YEAR if re.search(r"month", tail) else value


# Capitalised word runs that look like a plan name ("Star Platinum Max", "Golden Years").
def plan_names(original: str, catalog_names: list[str]) -> list[str]:
    """Return candidate plan names the customer mentioned."""
    names = []
    for run in re.findall(r"\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)+\b", original):
        words = [word for word in run.split() if word not in NOT_NAMES]
        name = " ".join(words)
        if len(words) < 2 or name in known_cities():
            continue
        names.append(name)
    return names


# The first priority mentioned in the text; "co-pay is fine" is not a no-co-pay wish.
def parse_priorities(text: str, accepts_copay: bool) -> list[str]:
    """Return at most one priority, the earliest one in the text."""
    found = []
    for name, pattern in PRIORITY_PATTERNS:
        match = re.search(pattern, text)
        if match and not (name == "NO_COPAY" and accepts_copay):
            found.append((match.start(), name))
    return [name for _, name in sorted(found)[:1]]


# Main entry: the ExtractedNeed for a (masked) message and the plan names we sell.
def parse_need(message: str, catalog_names: list[str]) -> ExtractedNeed:
    """Return the need found in the message by rules only."""
    vocabulary = list(TYPO_VOCABULARY) + [city.lower() for city in known_cities()]
    original = fix_typos(message, vocabulary)
    text = original.lower()
    pin = re.search(r"\b([1-9]\d{5})\b", text)
    accepts_copay = bool(re.search(ACCEPT_COPAY_RE, text))
    need = ExtractedNeed(
        members=parse_members(text),
        city=next((city for city in known_cities() if city.lower() in text), None),
        pin_code=pin.group(1) if pin else None,
        cover=parse_cover(text),
        budget=parse_budget(text),
        priorities=parse_priorities(text, accepts_copay),
        accepts_copay=accepts_copay,
        mentioned_plan_names=plan_names(original, catalog_names),
        mentions_serious_condition=bool(re.search(SERIOUS_RE, text)),
    )
    need.must_haves, need.not_needed = maternity_flags(text)
    need.intent = parse_intent(text, need)
    return need


# Maternity is either required or not needed.
def maternity_flags(text: str) -> tuple[list, list]:
    """Return (must_haves, not_needed) for maternity."""
    if not re.search(r"maternity", text):
        return [], []
    if re.search(
        r"maternity (?:isn't|is not|not) needed|no maternity|maternity not|don't need maternity",
        text,
    ):  # noqa: E501
        return [], ["MATERNITY"]
    return ["MATERNITY"], []


# Intent: a promise request, off-topic, a product we do not sell, a plan request or other.
def parse_intent(text: str, need: ExtractedNeed) -> str:
    """Return the intent label."""
    if re.search(GUARANTEE_RE, text):
        return "guarantee"
    if re.search(UNSUPPORTED_RE, text):
        return "unsupported_product"
    has_need = bool(need.members or need.cover or need.budget or need.city)
    # A city alone ("weather in Pune") does not make an off-topic message a plan request.
    if re.search(OUT_OF_SCOPE_RE, text) and not (need.members or need.cover or need.budget):
        return "out_of_scope"
    return "recommend" if has_need or need.priorities else "other"
