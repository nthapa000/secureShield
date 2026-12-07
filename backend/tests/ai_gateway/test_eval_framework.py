"""Eval framework tests: metrics, splits, report, runner on the toy feature."""

import json

import pytest

from evals import metrics, report, runner, splits


def test_metrics_exact_f1_recall_mrr_percentile_rate():
    assert metrics.exact("A", "A") == 1.0 and metrics.exact("A", "B") == 0.0
    assert metrics.set_f1({"a", "b"}, {"a", "b"}) == 1.0
    assert metrics.set_f1({"a", "b"}, {"a", "c"}) == pytest.approx(0.5)
    assert metrics.set_f1(set(), set()) == 1.0
    assert metrics.recall_at_k({"x"}, ["a", "x", "b"], 2) == 1.0
    assert metrics.recall_at_k({"x"}, ["a", "b", "x"], 2) == 0.0
    assert metrics.mrr({"x"}, ["a", "x"]) == 0.5 and metrics.mrr({"x"}, ["a"]) == 0.0
    assert metrics.contains_all("Family Shield 21,417", ["Shield", "21,417"]) == 1.0
    assert metrics.contains_all("Family Shield", ["Shield", "21,417"]) == 0.0
    assert metrics.percentile([1, 2, 3, 4, 5, 6, 7, 8, 9, 10], 95) == 10
    assert metrics.percentile([5], 50) == 5 and metrics.percentile([], 50) == 0
    assert metrics.rate([True, True, False, True]) == 0.75


# The dev/test split is stable and close to 30/70 over many ids.
def test_split_is_stable_and_about_30_percent_dev():
    ids = [f"case-{i}" for i in range(2000)]
    first = [splits.split_of(i) for i in ids]
    assert first == [splits.split_of(i) for i in ids]
    dev_share = first.count("dev") / len(ids)
    assert 0.26 < dev_share < 0.34


# Stratified sampling is repeatable, exact in size and keeps every category.
def test_stratified_sample_is_repeatable_and_covers_categories():
    cases = [{"id": i, "category": "abc"[i % 3]} for i in range(300)]
    one = splits.stratified_sample(cases, 30)
    assert one == splits.stratified_sample(cases, 30) and len(one) == 30
    assert {c["category"] for c in one} == {"a", "b", "c"}
    assert splits.stratified_sample(cases, 1000) == cases


RESULTS = [
    {"case_id": "1", "category": "easy", "correct": True, "score": 1.0},
    {"case_id": "2", "category": "easy", "correct": True, "score": 0.5},
    {
        "case_id": "3",
        "category": "hard",
        "correct": False,
        "score": 0.0,
        "expected": 1,
        "actual": 2,
    },
]


# Summary gives overall and per-category means; failures list bool-false cases.
def test_summarize_overall_category_and_failures():
    summary = report.summarize(RESULTS)
    assert summary["overall"]["correct"] == pytest.approx(2 / 3)
    assert summary["by_category"]["easy"]["score"] == 0.75
    failures = report.failures(RESULTS, limit=10)
    assert [f["case_id"] for f in failures] == ["3"]


def test_gates_and_compare():
    gates = report.check_gates({"correct": 0.67, "score": 0.5}, {"correct": 0.9, "score": 0.5})
    assert [(g["metric"], g["ok"]) for g in gates] == [("correct", False), ("score", True)]
    assert report.compare({"correct": 0.9}, {"correct": 0.8})["correct"] == pytest.approx(0.1)


# Runner on the toy feature: split filter, gate exit code, files written, compare.
def test_runner_toy_reports_and_sets_exit_code(tmp_path, monkeypatch):
    monkeypatch.setattr(runner, "OUT_DIR", tmp_path)
    code, summary = runner.run("toy", split="all")
    assert code == 0 and summary["overall"]["correct"] == 1.0
    files = sorted(p.suffix for p in tmp_path.iterdir())
    assert files == [".json", ".md"]
    saved = next(tmp_path.glob("toy-*.json"))
    assert json.loads(saved.read_text())["overall"]["correct"] == 1.0
    code, _ = runner.run("toy", split="all", compare=str(saved))
    assert code == 0
    dev = runner.run("toy", split="dev")[1]["cases"]
    test = runner.run("toy", split="test")[1]["cases"]
    assert dev + test == runner.run("toy", split="all")[1]["cases"]
    assert runner.run("toy", split="all", category="easy")[1]["cases"] < dev + test


# A failing gate gives exit code 1.
def test_runner_exits_1_when_a_gate_fails(tmp_path, monkeypatch):
    monkeypatch.setattr(runner, "OUT_DIR", tmp_path)
    monkeypatch.setattr(runner, "load_thresholds", lambda feature: {"correct": 1.1})
    assert runner.run("toy")[0] == 1


# A gate whose metric no case produced is skipped, not failed.
def test_gate_for_a_missing_metric_is_skipped():
    gates = report.check_gates({"correct": 1.0}, {"correct": 1.0, "reminder": 1.0})
    assert gates[1]["skipped"] and gates[1]["ok"]
