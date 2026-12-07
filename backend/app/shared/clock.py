"""The only source of "today" and "now" in product code (MAIN_PLAN 8.2)."""

from datetime import UTC, date, datetime
from zoneinfo import ZoneInfo

from app.config import get_settings

INDIA_TZ = ZoneInfo("Asia/Kolkata")


# Business date: DEMO_TODAY when set, otherwise the real date in India.
def today() -> date:
    """Return today's business date."""
    demo = get_settings().demo_today
    return demo if demo else datetime.now(INDIA_TZ).date()


# Current UTC timestamp for TIMESTAMPTZ columns.
def now() -> datetime:
    """Return the current time in UTC."""
    return datetime.now(UTC)
