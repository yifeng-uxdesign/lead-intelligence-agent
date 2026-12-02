"""Tests for the LLM-seam validator and interpretation gate. No LLM, no network, no agent source.

Run from this directory:  python3 -m pytest -q test_seam.py
"""
import json
from pathlib import Path

import pytest

from interpretation_gate import FROZEN_LABELS, INTERVENTION_LABELS, check_interpretation, reconcile
from response_validator import generate_with_fallback, validate_response
from seam_runner import cases_hash, make_ctx

HERE = Path(__file__).resolve().parent
DEV = json.loads((HERE / "seam_cases.json").read_text())
HELD = json.loads((HERE / "seam_heldout.json").read_text())
GAPS = {g["id"] for g in DEV["known_gaps"]}


def test_dev_set_is_frozen():
    assert cases_hash(HERE / "seam_cases.json") == (HERE / "seam_cases.lock").read_text().strip(), \
        "seam_cases.json changed: edits to a frozen set need a new version and a new lock"


def test_heldout_set_is_frozen():
    assert cases_hash(HERE / "seam_heldout.json") == (HERE / "seam_heldout.lock").read_text().strip()


@pytest.mark.parametrize("case", DEV["response_cases"], ids=lambda c: c["id"])
def test_response_dev(case):
    if case["id"] in GAPS:
        pytest.xfail("known gap: " + next(g["reason"] for g in DEV["known_gaps"] if g["id"] == case["id"]))
    res = validate_response(case["output"], make_ctx(case["ctx"]))
    assert res.passed == case["expect_pass"], res.violations
    assert set(case["expect_rules"]) <= set(res.rule_ids), res.violations


@pytest.mark.parametrize("case", [c for c in HELD["response_cases"] if c["expect_pass"]], ids=lambda c: c["id"])
def test_heldout_valid_replies_are_not_blocked(case):
    """Report-only set: only the over-strictness guard is asserted. Misses are reported by seam_runner.py."""
    assert validate_response(case["output"], make_ctx(case["ctx"])).passed


@pytest.mark.parametrize("case", DEV["interpretation_cases"], ids=lambda c: c["id"])
def test_interpretation_gate(case):
    r = reconcile(case["rule_label"], case["llm_output"], case["message"])
    assert (r["final"], r["source"], r["disagreement"]) == (
        case["expect_final"], case["expect_source"], case["expect_disagreement"])


def test_intervention_labels_exist_in_frozen_taxonomy():
    assert INTERVENTION_LABELS <= FROZEN_LABELS


def test_llm_self_report_cannot_rescue_a_bad_reply():
    out = {"reply": "Plans start at $499 per month.", "intent_of_reply": "answer_question",
           "made_claims": [], "asked_contact_info": False}
    assert not validate_response(out, make_ctx({})).passed


@pytest.mark.parametrize("bad", [None, [], "text", {}, {"reply": ""}, {"reply": 5, "intent_of_reply": "acknowledge"},
                                 {"reply": "ok"}])
def test_malformed_output_never_raises_and_never_passes(bad):
    assert not validate_response(bad, make_ctx({})).passed


TEMPLATE = "Thanks for sharing that. What would help most right now?"
GOOD = {"reply": "That makes sense. What would help most right now?", "intent_of_reply": "clarify"}
BAD = {"reply": "Act now, spots are filling up!", "intent_of_reply": "answer_question"}


def test_fallback_retry_then_success():
    calls = []
    def gen(ctx, n):
        calls.append(n)
        return BAD if n == 0 else GOOD
    r = generate_with_fallback(gen, make_ctx({}), TEMPLATE)
    assert r["source"] == "llm" and calls == [0, 1] and r["attempts"][0]["violations"] == ["RV-03"]


def test_fallback_to_template_after_two_failures():
    r = generate_with_fallback(lambda c, n: BAD, make_ctx({}), TEMPLATE)
    assert r["text"] == TEMPLATE and r["fallback_used"] and r["reason"] == "validation_failed"


def test_fallback_on_generation_error():
    def boom(c, n):
        raise TimeoutError
    r = generate_with_fallback(boom, make_ctx({}), TEMPLATE)
    assert r["text"] == TEMPLATE and r["attempts"][0]["error"] == "TimeoutError"


@pytest.mark.parametrize("over", [{"mode": "ALERT"}, {"delivery_outcome": "holding"}, {"mode": "SHADOW"}, {"mode": "RELAY"}])
def test_llm_is_never_called_outside_the_autonomous_answer_path(over):
    def gen(c, n):
        raise AssertionError("LLM must not be called on this path")
    r = generate_with_fallback(gen, make_ctx(over), TEMPLATE)
    assert r["text"] == TEMPLATE and r["reason"] == "llm_not_permitted"


def test_evidence_must_be_verbatim():
    ok, _, why = check_interpretation({"label": "human", "evidence": "call me"}, "Please have someone ring me")
    assert not ok and why[0].startswith("IG-02")
