"""Report-only held-out for the qualification evaluator (iteration 3, step 2).

Runs each message sequence through the real orchestrator path (fact memory, then evaluator)
and compares the outcome with the label written before the evaluator existed.
Usage: python3 conformance/run_heldout_qualification.py
"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.domain.lead_facts import record_fact  # noqa: E402
from src.domain.qualification import evaluate_qualification  # noqa: E402
from src.signals.fact_extractor import extract_facts  # noqa: E402


def run(case):
    m: dict = {}
    for turn, msg in enumerate(case["messages"], 1):
        for f in extract_facts(msg):
            record_fact(m, f.field, f.value, turn=turn, evidence=f.evidence, status=f.status)
    return evaluate_qualification(m)


def main():
    path = os.path.join(os.path.dirname(__file__), "heldout_qualification.json")
    cases = json.load(open(path))["cases"]
    ok = 0
    dq_wrong = 0
    for c in cases:
        r = run(c)
        got_dq = sorted({d["id"] for d in r["disqualifiers"]})
        good = r["outcome"] == c["expected"] and got_dq == sorted(c["disqualifiers"])
        ok += good
        if r["outcome"] == "disqualified" and c["expected"] != "disqualified":
            dq_wrong += 1
        if not good:
            print(f"  FAIL {c['id']}: expected {c['expected']} {c['disqualifiers']} got {r['outcome']} {got_dq}; unmet={r['unmet']}")
    print(f"heldout_qualification  cases={len(cases)} pass={ok}/{len(cases)} wrongful_disqualifications={dq_wrong}")


if __name__ == "__main__":
    main()
