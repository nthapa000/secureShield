"""Eval runner: python -m evals.runner <feature> [--split dev|test|all] [--n N] [--provider P].

Loads the feature's cases (cases.yaml or its check.load_cases()), filters by split and
category, samples stratified, runs check.run_case for each, then writes a JSON and a
markdown report and exits 1 when a gate in thresholds.yaml fails (docs/AI_EVALS.md section 5).
"""

import argparse
import importlib
import json
import sys
import time
from pathlib import Path

import yaml
from sqlalchemy.orm import Session

from app.config import get_settings
from app.shared.db import get_engine
from evals import report, splits

EVALS_DIR = Path(__file__).resolve().parent
OUT_DIR = EVALS_DIR / "out"


# The feature's gates from thresholds.yaml.
def load_thresholds(feature: str) -> dict[str, float]:
    """Return metric name to minimum score."""
    path = EVALS_DIR / feature / "thresholds.yaml"
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}


# Cases from the adapter's load_cases() when it has one, else from cases.yaml.
def load_cases(feature: str, check_module) -> list[dict]:
    """Return the feature's cases, each with an id and a category."""
    if hasattr(check_module, "load_cases"):
        return check_module.load_cases()
    path = EVALS_DIR / feature / "cases.yaml"
    return yaml.safe_load(path.read_text(encoding="utf-8")) or []


# Keep one split and one category, then sample n cases spread over the categories.
def select_cases(cases: list[dict], split: str, n: int | None, category: str | None) -> list[dict]:
    """Apply the --split, --category and --n options."""
    if split != "all":
        cases = [c for c in cases if splits.split_of(str(c.get("id"))) == split]
    if category:
        cases = [c for c in cases if str(c.get("category")) == category]
    return splits.stratified_sample(cases, n) if n else cases


# Write the JSON and markdown reports for one run and return the JSON path.
def write_reports(feature: str, summary: dict) -> Path:
    """Save the run under evals/out."""
    OUT_DIR.mkdir(exist_ok=True)
    stamp = int(time.time())
    json_path = OUT_DIR / f"{feature}-{stamp}.json"
    json_path.write_text(json.dumps(summary, indent=2, default=str), encoding="utf-8")
    (OUT_DIR / f"{feature}-{stamp}.md").write_text(
        report.render_markdown(feature, summary), encoding="utf-8"
    )
    return json_path


# Run the cases with the chosen provider (restored afterwards); results get id and category.
def run_cases(feature: str, cases: list[dict], provider: str | None) -> list[dict]:
    """Return one result dict per case."""
    run_case = importlib.import_module(f"evals.{feature}.check").run_case
    settings = get_settings()
    previous = settings.llm_provider
    if provider:
        settings.llm_provider = provider
    try:
        with Session(get_engine()) as session:
            outputs = [(case, run_case(session, case)) for case in cases]
    finally:
        settings.llm_provider = previous
    return [
        {"case_id": case.get("id"), "category": case.get("category", "all"), **out}
        for case, out in outputs
    ]


# The whole run: returns (exit code, summary dict).
def run(
    feature: str,
    split: str = "all",
    n: int | None = None,
    provider: str | None = None,
    category: str | None = None,
    compare: str | None = None,
) -> tuple[int, dict]:
    """Run one feature's eval and check its gates."""
    check_module = importlib.import_module(f"evals.{feature}.check")
    cases = select_cases(load_cases(feature, check_module), split, n, category)
    results = run_cases(feature, cases, provider)
    summary = {"cases": len(cases), "split": split, **report.summarize(results)}
    summary["gates"] = report.check_gates(summary["overall"], load_thresholds(feature))
    summary["failures"] = report.failures(results)
    if compare:
        previous = json.loads(Path(compare).read_text(encoding="utf-8"))["overall"]
        summary["delta"] = report.compare(summary["overall"], previous)
    write_reports(feature, summary)
    return (0 if all(g["ok"] for g in summary["gates"]) else 1), summary


# Print the gate table for the terminal.
def print_summary(feature: str, summary: dict) -> None:
    """Show the gates, then the failing cases."""
    print(f"eval {feature}: {summary['cases']} cases (split {summary['split']})")
    for gate in summary["gates"]:
        verdict = "SKIP (no cases)" if gate.get("skipped") else "PASS" if gate["ok"] else "FAIL"
        score = "   n/a" if gate["score"] is None else f"{gate['score']:6.3f}"
        print(f"  {gate['metric']:<35} {score} >= {gate['gate']:<5} {verdict}")
    for failure in summary["failures"]:
        print(f"  failing: {failure}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run one feature's eval set.")
    parser.add_argument("feature")
    parser.add_argument("--split", choices=["dev", "test", "all"], default="all")
    parser.add_argument("--n", type=int, default=None)
    parser.add_argument(
        "--provider", choices=["fake", "anthropic", "openai", "groq", "down"], default=None
    )
    parser.add_argument("--category", default=None)
    parser.add_argument("--compare", default=None)
    args = parser.parse_args()
    code, result = run(args.feature, args.split, args.n, args.provider, args.category, args.compare)
    print_summary(args.feature, result)
    sys.exit(code)
