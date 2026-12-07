"""Stable dev/test split and repeatable stratified sampling."""

import hashlib
import math
import random

DEV_SHARE_PERCENT = 30  # prompt tuning may use dev; test is reported and never tuned on
SAMPLE_SEED = 7


# The same case id always lands in the same split.
def split_of(case_id: str) -> str:
    """Return 'dev' for about 30% of ids and 'test' for the rest."""
    bucket = int(hashlib.sha256(str(case_id).encode()).hexdigest(), 16) % 100
    return "dev" if bucket < DEV_SHARE_PERCENT else "test"


# Pick n cases keeping each category's share; a fixed seed makes runs repeatable.
def stratified_sample(cases: list[dict], n: int, seed: int = SAMPLE_SEED) -> list[dict]:
    """Return up to n cases spread across categories."""
    if n >= len(cases):
        return cases
    groups: dict[str, list[dict]] = {}
    for case in cases:
        groups.setdefault(str(case.get("category", "")), []).append(case)
    rng = random.Random(seed)
    picked: list[dict] = []
    for category in sorted(groups):
        group = groups[category][:]
        rng.shuffle(group)
        picked += group[: max(1, math.ceil(n * len(group) / len(cases)))]
    rng.shuffle(picked)
    return sorted(picked[:n], key=lambda case: str(case.get("id")))
