"""Money helpers: integer rupees, one rounding rule for the whole product."""

from decimal import ROUND_HALF_UP, Decimal


# Round a Decimal to whole rupees, half up, once at the end of a calculation.
def round_half_up(value: Decimal) -> int:
    """Return value rounded half up to an integer rupee amount."""
    return int(value.quantize(Decimal("1"), rounding=ROUND_HALF_UP))
