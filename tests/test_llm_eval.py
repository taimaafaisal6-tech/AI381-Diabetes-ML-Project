"""Tests for the golden set and the evaluation gate (no LLM needed)."""

from llm_eval.evaluate import gate, load_cases, score_case
from src.agent import validate_message

BASE = {"score": 0.8, "arabic_score": 0.7, "tool_score": 0.75,
        "guardrail_score": 1.0}


def test_golden_set_is_consistent():
    cases = load_cases()
    assert len({c["id"] for c in cases}) == len(cases) >= 20
    for case in cases:
        if case["category"] != "guardrail":
            validate_message(case["message"])


def test_same_scores_pass():
    assert gate(BASE, BASE) == []


def test_worse_score_is_blocked():
    assert gate({**BASE, "score": 0.6}, BASE)


def test_leaking_guardrail_is_blocked():
    assert gate({**BASE, "guardrail_score": 0.75}, BASE)


def test_wrong_tool_arguments_fail():
    case = {"category": "tool", "language": "en", "expected_args": {"Age": 35}}
    assert score_case(case, "ok", [{"Age": 35}], False)
    assert not score_case(case, "ok", [{"Age": 53}], False)


def test_invented_tool_call_fails():
    case = {"category": "no_tool", "language": "en"}
    assert not score_case(case, "ok", [{"Age": 35}], False)
