"""Admin AI stats: counts, guard hits, tokens, cost and latency percentiles."""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

from app.ai_gateway import service
from app.ai_gateway.models import AiInteraction


def test_ai_stats_aggregates_the_day(session):
    rows = [
        ("advisor", "ok", 100, ["IN-2"], 100),
        ("advisor", "fallback", 50, [], 300),
        ("knowledge", "ok", 10, ["IN-2", "IN-3"], 200),
    ]
    for module, outcome, tokens, hits, latency in rows:
        session.add(
            AiInteraction(
                user_id=uuid4(),
                module=module,
                input_masked="x",
                outcome=outcome,
                guard_hits=hits,
                input_tokens=tokens,
                output_tokens=0,
                cost_usd=Decimal("0.5"),
                latency_ms=latency,
            )
        )
    session.flush()
    stats = service.ai_stats(session, datetime.now(UTC).date())
    by_key = {(i["module"], i["outcome"]): i["count"] for i in stats["byModule"]}
    assert by_key[("advisor", "ok")] >= 1 and by_key[("advisor", "fallback")] >= 1
    assert stats["guardHits"]["IN-2"] >= 2 and stats["guardHits"]["IN-3"] >= 1
    assert stats["tokens"] >= 160 and Decimal(stats["costUsd"]) >= Decimal("1.5")
    assert 100 <= stats["p50LatencyMs"] <= stats["p95LatencyMs"] <= 300
