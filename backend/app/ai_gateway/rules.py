"""Pure gateway rules: cost and limit decisions. No database, no network."""

import math
from decimal import Decimal

TOKENS_PER_MILLION = Decimal(1_000_000)


# USD cost of one call from token counts and the per-million prices in .env.
def cost_usd(
    input_tokens: int, output_tokens: int, price_in_per_mtok: Decimal, price_out_per_mtok: Decimal
) -> Decimal:
    """Return the exact cost of a call in USD."""
    return (
        Decimal(input_tokens) * price_in_per_mtok + Decimal(output_tokens) * price_out_per_mtok
    ) / TOKENS_PER_MILLION


# RATE-1: blocked once the user already made `limit` calls in the last minute.
def over_rate_limit(calls_last_minute: int, limit: int) -> bool:
    """Return True if one more call would exceed the per-minute limit."""
    return calls_last_minute >= limit


# BUDGET-1: blocked once the user's tokens today reach the daily allowance.
def over_token_budget(tokens_today: int, limit: int) -> bool:
    """Return True if the daily token allowance is used up."""
    return tokens_today >= limit


# BUDGET-1: blocked once everyone's spend today reaches the daily USD budget.
def over_daily_budget(spent_today: Decimal, budget: Decimal) -> bool:
    """Return True if the daily USD budget is used up."""
    return spent_today >= budget


# Nearest-rank percentile (0 for an empty list); used for latency p50 and p95.
def percentile(values: list[int], pct: int) -> int:
    """Return the value at the given percentile of values."""
    if not values:
        return 0
    ordered = sorted(values)
    return ordered[math.ceil(pct / 100 * len(ordered)) - 1]
