"""Pure gateway rules: cost and limit decisions."""

from decimal import Decimal

from app.ai_gateway import rules


# Cost is tokens times the per-million price, as exact Decimal.
def test_cost_is_tokens_times_price_per_million():
    cost = rules.cost_usd(1_000_000, 500_000, Decimal("1"), Decimal("5"))
    assert cost == Decimal("3.5")
    assert rules.cost_usd(0, 0, Decimal("1"), Decimal("5")) == Decimal("0")


# The 11th call in a minute is over a limit of 10; the 10th is fine.
def test_rate_limit_blocks_from_the_limit_onwards():
    assert not rules.over_rate_limit(9, 10)
    assert rules.over_rate_limit(10, 10)


# Token and USD budgets block once the limit is reached.
def test_budgets_block_at_the_limit():
    assert not rules.over_token_budget(19_999, 20_000)
    assert rules.over_token_budget(20_000, 20_000)
    assert rules.over_daily_budget(Decimal("2.00"), Decimal("2.0"))
    assert not rules.over_daily_budget(Decimal("1.99"), Decimal("2.0"))
