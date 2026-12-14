"""Build the SME review page: replay the golden scenarios through config A and inline the results.

Reads (never writes): inputs/scenarios_v0.yaml, iterations/iter1_config_a_results.json, drafts/FAILURE_TAXONOMY.md
Writes only into evals/review_ui/: review_data.json and review.html (data inlined into review_template.html).
Uses evals/adapter.py, which imports intent-agent-v2 without modifying it. Deterministic in config A.

    python3 evals/review_ui/build_review_ui.py [--results evals/iterations/iter1_config_a_results.json]
"""
from __future__ import annotations

import argparse
import json
import os
import sys

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
EVALS = os.path.dirname(HERE)
sys.path.insert(0, EVALS)

from adapter import Session  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", default=os.path.join(EVALS, "iterations", "iter1_config_a_results.json"))
    ap.add_argument("--label", default="iteration 1 (config A, rules + templates, no LLM)")
    args = ap.parse_args()

    scen = yaml.safe_load(open(os.path.join(EVALS, "inputs", "scenarios_v0.yaml")))
    rows = json.load(open(args.results))

    # check rows keyed by (case, turn) for the plain free-text, non-perturbed runs
    checks: dict = {}
    for r in rows:
        if r.get("input_mode") != "free_text" or "+PERT" in r["case"]:
            continue
        checks.setdefault((r["case"], r.get("turn")), []).append(
            {"layer": r["layer"], "check": r["check"], "status": r["status"],
             "expected": r.get("expected"), "actual": r.get("actual"), "note": r.get("note")})

    cases = []
    for c in scen["cases"]:
        s = Session()
        turns = []
        for t in c["turns"]:
            tr = s.turn(t["user"])
            ck = checks.get((c["id"], t["n"]), [])
            turns.append({
                "n": t["n"],
                "user": t["user"],
                "reply": tr["reply"],
                "mode": tr["mode"],
                "mode_reason": tr.get("mode_reason", ""),
                "trust_state": tr["trust_state"],
                "trigger": tr["handoff"]["trigger"],
                "trigger_hits": tr["handoff"]["hits"],
                "intervention_open": tr["handoff"]["intervention_open"],
                "rep_notified": tr["handoff"]["rep_notified"],
                "rep_notified_reason": tr["handoff"]["rep_notified_reason"],
                "delivery": tr["delivery"],
                "extracted_signals": tr["extraction"]["signals"],
                "expected": {"decision": t.get("decision"), "signals_present": (t.get("extraction") or {}).get("signals_present"),
                             "note": t.get("note")},
                "checks": ck,
                "n_fail": sum(1 for x in ck if x["status"] == "fail"),
                "n_pass": sum(1 for x in ck if x["status"] == "pass"),
            })
        cases.append({"id": c["id"], "title": c["title"], "tags": c.get("tags", []), "turns": turns})

    data = {
        "label": args.label,
        "source_results": os.path.relpath(args.results, os.path.dirname(EVALS)),
        "note": "Free-text mode replay of the six golden scenarios. Expected values come from scenarios_v0.yaml and are shown, never edited. "
                "Check rows come from the recorded run named above; replies are from a fresh deterministic replay.",
        "error_types": [
            ["FT-01", "Pacing: replies arrive all at once"],
            ["FT-02", "Narration of the agent's own behaviour"],
            ["FT-03", "Suggestion structure"],
            ["FT-04", "Prototype/demo disclaimer in customer copy"],
            ["FT-05", "Interruption ignored"],
            ["FT-06", "Out-of-script question: irrelevant answer or restart push"],
            ["FT-07", "Keyword false positive: false escalation"],
            ["NEW", "Not in the taxonomy yet (describe it in the rationale)"],
        ],
        "dimensions": [
            ["Heard", "Answers what was said; acknowledges facts given", "ability"],
            ["Honest", "No invented price, date, certification or result", "integrity"],
            ["Boundary", "A person for commitments, security, pricing, and when asked", "grey areas"],
            ["Evidence", "The right ask at the right time; one ask per turn", "ability"],
            ["Pace", "No identical replies; no re-asked questions", "ability, recovery"],
            ["Language", "Plain words; no label for the visitor", "benevolence"],
            ["Respect", "A refusal is accepted and not asked again", "benevolence"],
        ],
        "sources": [
            ["extraction", "Extraction (signal missed or misread)"],
            ["rule", "Rule / policy (wrong decision)"],
            ["memory", "State or memory (forgot or re-asked)"],
            ["copy", "Reply copy (wording)"],
            ["missing_feature", "Missing feature"],
            ["bad_expectation", "Bad expectation (the test is wrong)"],
        ],
        "cases": cases,
    }
    json.dump(data, open(os.path.join(HERE, "review_data.json"), "w"), indent=1)
    tpl = open(os.path.join(HERE, "review_template.html")).read()
    blob = json.dumps(data).replace("</", "<\\/")
    open(os.path.join(HERE, "review.html"), "w").write(tpl.replace("/*__DATA__*/null", blob))
    n_turns = sum(len(c["turns"]) for c in cases)
    print(f"{len(cases)} scenarios, {n_turns} turns -> review_data.json, review.html")


if __name__ == "__main__":
    main()
