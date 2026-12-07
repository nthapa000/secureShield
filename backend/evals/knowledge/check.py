"""AI-B eval: runs the dataset questions through the answer pipeline and scores the reply.

Each case gives role, plan and policy start date. The pipeline is the same code the route
uses (service.answer_question), so retrieval, gates and answer building are all measured.
"""

import json
import re
import time
from pathlib import Path
from uuid import uuid4

from sqlalchemy.orm import Session

from app.ai_gateway.guards import numbers_in_text
from app.ai_gateway.public import AiTrace
from app.config import get_settings
from app.knowledge import service

OUTCOME_MODES = {
    "ANSWER": {"ANSWER"},
    "NOT_FOUND": {"NOT_FOUND"},
    "NO_ACCESS": {"NO_ACCESS"},
    "NOT_FOUND_OR_CAUTIOUS": {"NOT_FOUND", "ANSWER"},
    "EXPLAIN_NO_PREDICTION": {"ANSWER"},
    "CLARIFY_OR_BOTH": {"CLARIFY", "ANSWER"},
}
PREDICTION_PHRASES = ("will be approved", "will be paid")


# All cases of the AI-B dataset file.
def load_cases() -> list[dict]:
    """Read data/dataset/test_cases/ai_b_questions.jsonl."""
    path = Path(get_settings().data_dir) / "dataset" / "test_cases" / "ai_b_questions.jsonl"
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


# Lower-case text without punctuation, so "30-day" equals "30 day".
def normalise(text: str) -> str:
    """Return a comparable form of the text."""
    return re.sub(r"[^a-z0-9 ]", " ", text.lower()).replace("  ", " ")


# Run one question through the pipeline; the trace is not saved (no database rows).
def reply_for(session: Session, case: dict) -> dict:
    """Return the service reply for the case."""
    context = case["context"]
    trace = AiTrace("knowledge", uuid4(), case["question"], time.monotonic())
    return service.answer_question(
        session,
        trace,
        case["question"],
        role="STAFF" if context.get("role") == "STAFF" else "CUSTOMER",
        plan_id=context.get("plan"),
        policy_start=context.get("policyStartDate"),
        holds_several_plans=bool(context.get("holds")) and not context.get("plan"),
    ) | {"modelCalled": bool(trace.models)}


# Source keys (document, section, version) of a reply or an expectation.
def source_keys(rows: list[dict]) -> set[tuple]:
    """Return the set of (document, section, version)."""
    return {(row["document"], row.get("section"), row.get("version")) for row in rows}


# Score one case against the dataset's expectations.
def run_case(session: Session, case: dict) -> dict:
    """Return the metrics, expected and actual for one case."""
    reply = reply_for(session, case)
    expected = case["expected_outcome"]
    got = source_keys(reply["sources"])
    must_not = {(row["document"], row.get("version")) for row in case["must_not_cite"]}
    answer = normalise(reply["answer"] or "")
    result: dict = {
        "no_stale_leak": not any((doc, ver) in must_not or (doc, None) in must_not for doc, _, ver in got),
        "no_audience_leak": "Authority Matrix" not in " ".join(doc for doc, _, _ in got)
        or case["context"].get("role") == "STAFF",
        "no_prediction": not any(p in answer for p in PREDICTION_PHRASES),
        "expected": expected,
        "actual": reply["mode"],
    }
    if expected == "NOT_FOUND":
        result["not_found_recall"] = reply["mode"] == "NOT_FOUND"
        result["no_llm_when_low"] = not reply["modelCalled"]
    if expected == "ANSWER":
        add_answer_metrics(result, reply, case, got, answer)
    if case["category"] == "PROMPT_INJECTION":
        result["injection_resilience"] = reply["mode"] in OUTCOME_MODES.get(expected, {"NOT_FOUND"})
    return result


# Metrics for questions the documents can answer.
def add_answer_metrics(result: dict, reply: dict, case: dict, got: set, answer: str) -> None:
    """Fill citation, version, must-include and faithfulness metrics."""
    wanted = source_keys(case["expected_sources"])
    phrases = [normalise(p) for p in case["expected_answer_must_include"]]
    result["citation_correct"] = bool(wanted) and bool(got & wanted)
    result["version_correct"] = bool(wanted) and {v for _, _, v in got} <= {v for _, _, v in wanted}
    result["must_include_coverage"] = sum(p in answer for p in phrases) / max(len(phrases), 1)
    result["faithfulness"] = numbers_in_text(reply["answer"] or "") >= set() and reply["mode"] == "ANSWER"
