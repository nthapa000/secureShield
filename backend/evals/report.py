"""Eval report: per-metric and per-category means, gates, failures, comparison, markdown."""

RESERVED_KEYS = {"case_id", "category", "expected", "actual"}


# Names of the metric values (numbers and booleans) in one case result.
def metric_items(result: dict) -> dict[str, float]:
    """Return the result's metrics as floats, without the bookkeeping keys."""
    return {
        key: float(value)
        for key, value in result.items()
        if key not in RESERVED_KEYS and isinstance(value, bool | int | float)
    }


# Mean of each metric over the results that have it.
def mean_by_metric(results: list[dict]) -> dict[str, float]:
    """Return metric name to mean value."""
    values: dict[str, list[float]] = {}
    for result in results:
        for key, value in metric_items(result).items():
            values.setdefault(key, []).append(value)
    return {key: sum(items) / len(items) for key, items in sorted(values.items())}


# Overall means and means per category.
def summarize(results: list[dict]) -> dict:
    """Return {'overall': ..., 'by_category': ...}."""
    categories = sorted({str(result.get("category", "all")) for result in results})
    return {
        "overall": mean_by_metric(results),
        "by_category": {
            category: mean_by_metric(
                [r for r in results if str(r.get("category", "all")) == category]
            )
            for category in categories
        },
    }


# The first `limit` cases where any boolean metric is False.
def failures(results: list[dict], limit: int = 10) -> list[dict]:
    """Return failing cases with expected and actual values for debugging."""
    failing = [
        r for r in results if any(v is False for k, v in r.items() if k not in RESERVED_KEYS)
    ]
    return [
        {key: r.get(key) for key in ("case_id", "category", "expected", "actual")}
        for r in failing[:limit]
    ]


# Each gate: metric, score, threshold and whether the score meets it.
# A metric no case produced is skipped (for example renewal cases when the big CSVs are absent).
def check_gates(overall: dict[str, float], thresholds: dict[str, float]) -> list[dict]:
    """Compare overall means with the thresholds file."""
    gates = []
    for metric, gate in thresholds.items():
        if metric not in overall:
            gates.append(
                {"metric": metric, "score": None, "gate": gate, "ok": True, "skipped": True}
            )
        else:
            score = overall[metric]
            gates.append({"metric": metric, "score": score, "gate": gate, "ok": score >= gate})
    return gates


# Change of each metric against a previous run (regression check in a PR).
def compare(current: dict[str, float], previous: dict[str, float]) -> dict[str, float]:
    """Return current minus previous for metrics present in both."""
    return {m: current[m] - previous[m] for m in current if m in previous}


# Human-readable report written next to the JSON file.
def render_markdown(feature: str, summary: dict) -> str:
    """Return a markdown report with gates, categories and failures."""
    lines = [f"# Eval {feature}: {summary['cases']} cases (split {summary['split']})", ""]
    lines += ["| metric | score | gate | result |", "|---|---|---|---|"]
    for gate in summary["gates"]:
        verdict = "SKIP" if gate.get("skipped") else "PASS" if gate["ok"] else "FAIL"
        score = "-" if gate["score"] is None else f"{gate['score']:.3f}"
        lines.append(f"| {gate['metric']} | {score} | {gate['gate']} | {verdict} |")
    metrics = sorted(summary["overall"])
    lines += ["", "## By category", "", "| category | " + " | ".join(metrics) + " |"]
    lines.append("|---|" + "---|" * len(metrics))
    for category, values in summary["by_category"].items():
        cells = " | ".join(f"{values[m]:.3f}" if m in values else "-" for m in metrics)
        lines.append(f"| {category} | {cells} |")
    if summary.get("delta"):
        lines += ["", "## Change since previous run", ""]
        lines += [f"- {m}: {d:+.3f}" for m, d in summary["delta"].items()]
    if summary["failures"]:
        lines += ["", "## First failing cases", ""]
        lines += [f"- {f}" for f in summary["failures"]]
    return "\n".join(lines) + "\n"
