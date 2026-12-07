"""Database reads for the gateway: usage counts for the limits and the admin stats."""

from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from uuid import UUID

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

from app.ai_gateway import rules
from app.ai_gateway.models import AiInteraction

RATE_WINDOW = timedelta(minutes=1)


# Start of the current UTC day (real time: limits count real requests, not DEMO_TODAY).
def day_start(now: datetime) -> datetime:
    """Return midnight UTC of the day containing now."""
    return now.replace(hour=0, minute=0, second=0, microsecond=0)


# How many AI requests the user finished in the last minute.
def calls_last_minute(session: Session, user_id: UUID, now: datetime) -> int:
    """Count the user's ai_interactions rows from the last 60 seconds."""
    query = select(func.count()).where(
        AiInteraction.user_id == user_id, AiInteraction.created_at >= now - RATE_WINDOW
    )
    return session.scalar(query) or 0


# Tokens the user used today (input plus output).
def tokens_today(session: Session, user_id: UUID, now: datetime) -> int:
    """Sum the user's tokens since midnight UTC."""
    query = select(
        func.coalesce(func.sum(AiInteraction.input_tokens + AiInteraction.output_tokens), 0)
    ).where(AiInteraction.user_id == user_id, AiInteraction.created_at >= day_start(now))
    return int(session.scalar(query) or 0)


# USD spent by everyone today.
def spent_today(session: Session, now: datetime) -> Decimal:
    """Sum cost_usd since midnight UTC."""
    query = select(func.coalesce(func.sum(AiInteraction.cost_usd), 0)).where(
        AiInteraction.created_at >= day_start(now)
    )
    return Decimal(session.scalar(query) or 0)


# Rows of one UTC day, as a query reused by the stats below.
def day_rows(day: date) -> Select:
    """Select the interactions created on the given UTC day."""
    start = datetime(day.year, day.month, day.day, tzinfo=UTC)
    return select(AiInteraction).where(
        AiInteraction.created_at >= start, AiInteraction.created_at < start + timedelta(days=1)
    )


# Admin numbers for one day: counts by module and outcome, guard hits, tokens, cost, latency.
def ai_stats(session: Session, day: date) -> dict:
    """Aggregate the day's ai_interactions rows."""
    rows = session.scalars(day_rows(day)).all()
    counts: dict[tuple[str, str], int] = {}
    guard_hits: dict[str, int] = {}
    for row in rows:
        counts[(row.module, row.outcome)] = counts.get((row.module, row.outcome), 0) + 1
        for hit in row.guard_hits or []:
            guard_hits[hit] = guard_hits.get(hit, 0) + 1
    latencies = [row.latency_ms for row in rows]
    return {
        "date": day.isoformat(),
        "byModule": [
            {"module": module, "outcome": outcome, "count": count}
            for (module, outcome), count in sorted(counts.items())
        ],
        "guardHits": guard_hits,
        "tokens": sum(row.input_tokens + row.output_tokens for row in rows),
        "costUsd": str(sum((row.cost_usd for row in rows), Decimal("0"))),
        "p50LatencyMs": rules.percentile(latencies, 50),
        "p95LatencyMs": rules.percentile(latencies, 95),
    }
