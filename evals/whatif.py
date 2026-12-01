"""What-if simulation of iteration-1 rule fixes WITHOUT touching source.

Throwaway runtime patches approximate the planned fixes (F-a human-request phrases,
F-b keyword false alarms, F-c follow-up holding variants). They are NOT the real
implementation; they answer "how much of the failure list can rule fixes reach?".
Results go to results/whatif.json; impact_analysis.py reads them.
"""
from __future__ import annotations

import contextlib
import itertools
import json
import os
import re
import sys

import adapter  # noqa: F401  (adds intent-agent-v2 to sys.path)
import checks

import src.application.signal_adapters as sa
import src.orchestrator as orch
import src.signals.extractor as ex

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True

_HUMAN_EXTRA = [re.compile(p) for p in (
    r"\b(?:let me|i want to|i'd like to|i would like to|can i|could i|i need to)\s+(?:still\s+)?(?:talk|speak|chat)\s+(?:to|with)\s+(?:someone|somebody|a person|a human|a rep|a real person|a salesperson)\b",
    r"\bi still want to (?:talk|speak) (?:to|with) (?:someone|somebody|a person)\b",
)]
_STAKE = [re.compile(p) for p in (
    r"\bmy (?:boss|manager)\b", r"\b(?:need|needs|needed|require|requires)\b.{0,20}\b(?:approval|sign[- ]?off)\b",
    r"\b(?:committee|board|cfo|procurement|legal)\b", r"\bsign[- ]?off\b", r"\bapproval\b")]
_COMP = ("competitor", "competition", "alternative to", "instead of", "gong", "zoominfo")
_FOLLOW = [
    None,  # original text
    "Thanks for the extra detail. It is with our team now, along with our conversation so far, and a person will follow up. I'll leave it with them rather than guess.",
    "I've noted that for our team. Someone will pick this up with you, and they can see everything you've shared here.",
]


@contextlib.contextmanager
def patched(fa=False, fb=False, fc=False):
    saved = []

    def setattr_(mod, name, val):
        saved.append((mod, name, getattr(mod, name)))
        setattr(mod, name, val)

    if fa:
        orig = ex.detect_human_request
        setattr_(ex, "detect_human_request",
                 lambda t: orig(t) or any(rx.search(ex._normalize(t)) for rx in _HUMAN_EXTRA))
    if fb:
        setattr_(sa, "_PRICING_LEXEMES", frozenset(("pricing", "price", "quote", "cost")))
        setattr_(ex, "detect_stakeholder_signal", lambda t: any(rx.search(ex._normalize(t)) for rx in _STAKE))
        setattr_(ex, "detect_competitor_mention", lambda t: any(n in ex._normalize(t) for n in _COMP))
    if fc:
        orig_h = orch.holding_response
        counter = itertools.count()

        def hold(trigger_type, *, follow_up=False, identity_question=False):
            text = orig_h(trigger_type, follow_up=follow_up, identity_question=identity_question)
            if follow_up:
                v = _FOLLOW[next(counter) % 3]
                if v:
                    return v
            return text
        setattr_(orch, "holding_response", hold)
    try:
        yield
    finally:
        for mod, name, val in reversed(saved):
            setattr(mod, name, val)


def run_all():
    recs = []
    for case in checks.SCEN["cases"]:
        for mode in ("free_text", "structured"):
            recs += checks.run_case(case, mode)["records"]
        for pert in checks.SCEN["perturbations"]:
            recs += checks.run_perturbation(case, pert)["records"]
    return recs


def key(r):
    return (r["case"], r["turn"], r["input_mode"], r["check"])


def heldout():
    sys.path.insert(0, os.path.join(adapter._ROOT))
    from conformance import run_backend
    from conformance.scoring import load_cases, score_run
    from pathlib import Path
    doc = load_cases(Path(adapter._ROOT) / "conformance" / "heldout.json")
    obs = {c["id"]: run_backend.observe_case(c) for c in doc["cases"]}
    run = score_run(doc, obs, ("understanding",))
    return dict(metrics=run["metrics"], passed=sum(c["status"] == "pass" for c in run["cases"]), total=len(run["cases"]))


def main():
    configs = {"baseline": {}, "F-a": dict(fa=True), "F-b": dict(fb=True), "F-c": dict(fc=True),
               "F-a+F-b+F-c": dict(fa=True, fb=True, fc=True)}
    out = {}
    base = None
    for name, kw in configs.items():
        with patched(**kw):
            recs = run_all()
            ho = heldout()
        by = {key(r): r["status"] for r in recs}
        if base is None:
            base = by
        flips = [dict(zip(("case", "turn", "mode", "check"), k), before=base[k], after=by[k])
                 for k in by if k in base and base[k] != by[k]]
        c = {s: sum(1 for v in by.values() if v == s) for s in ("pass", "fail", "unasserted", "not_evaluable")}
        out[name] = dict(counts=c, flips=flips, heldout=ho)
        print(name, c, "flips", len(flips), "heldout", ho["passed"], "/", ho["total"], ho["metrics"])
    json.dump(out, open(os.path.join(HERE, "results", "whatif.json"), "w"), indent=1, default=str)


if __name__ == "__main__":
    main()
