"""Eval runner: python -m evals.runner <feature> (make eval f=<feature>).

Loads evals/<feature>/cases.yaml, calls evals.<feature>.check.run_case for each case,
compares the averages with thresholds.yaml, prints a table and exits 1 on a failed gate.
"""

import importlib
import json
import sys
import time
from pathlib import Path

import yaml
from sqlalchemy.orm import Session

from app.shared.db import get_engine

EVALS_DIR = Path(__file__).resolve().parent


# Average each metric over all cases (booleans count as 1 or 0).
def average(results: list[dict]) -> dict[str, float]:
    """Return metric name to mean value."""
    metrics = {key for result in results for key in result}
    return {
        m: sum(float(r[m]) for r in results if m in r) / sum(1 for r in results if m in r)
        for m in sorted(metrics)
    }


# Run one feature's cases and return the process exit code.
def main(feature: str) -> int:
    """Run the eval for a feature and check its gates."""
    folder = EVALS_DIR / feature
    cases = yaml.safe_load((folder / "cases.yaml").read_text()) or []
    thresholds = yaml.safe_load((folder / "thresholds.yaml").read_text()) or {}
    run_case = importlib.import_module(f"evals.{feature}.check").run_case
    with Session(get_engine()) as session:
        results = [run_case(session, case) for case in cases]
    scores = average(results) if results else {}
    failed = False
    print(f"eval {feature}: {len(cases)} cases")
    for metric, gate in thresholds.items():
        score = scores.get(metric, 0.0)
        ok = score >= gate
        failed |= not ok
        print(f"  {metric:<35} {score:6.2f} >= {gate:<5} {'PASS' if ok else 'FAIL'}")
    out_dir = EVALS_DIR / "out"
    out_dir.mkdir(exist_ok=True)
    (out_dir / f"{feature}-{int(time.time())}.json").write_text(json.dumps(scores, indent=2))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
