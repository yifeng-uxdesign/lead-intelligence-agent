"""Evaluate the validator and interpretation gate on a case file. Report-only helper; no LLM."""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

from interpretation_gate import reconcile
from response_validator import ResponseContext, validate_response

HERE = Path(__file__).resolve().parent
BASE = dict(
    trust_state="CURIOSITY", mode="AUTONOMOUS", delivery_outcome="answer",
    allowed_moves=("answer_question", "ask_discovery_question", "acknowledge", "clarify"),
    allowed_facts=("Northstar shows each lead's conversation summary to the rep.", "The pilot runs for 30 days."),
)


def make_ctx(overrides: dict) -> ResponseContext:
    d = dict(BASE)
    d.update({k: tuple(v) if isinstance(v, list) else v for k, v in overrides.items()})
    return ResponseContext(**d)


def cases_hash(path: Path) -> str:
    data = json.loads(path.read_text())
    body = {k: v for k, v in data.items() if k != "_doc"}
    return hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()


def run_response(cases: list[dict]) -> list[dict]:
    rows = []
    for c in cases:
        res = validate_response(c["output"], make_ctx(c["ctx"]))
        got = set(res.rule_ids)
        need = set(c["expect_rules"])
        ok = (res.passed == c["expect_pass"]) and need <= got
        rows.append({"id": c["id"], "ok": ok, "passed": res.passed, "rules": sorted(got), "expected": sorted(need),
                     "detail": [v.detail for v in res.violations]})
    return rows


def run_interp(cases: list[dict]) -> list[dict]:
    rows = []
    for c in cases:
        r = reconcile(c["rule_label"], c["llm_output"], c["message"])
        ok = (r["final"], r["source"], r["disagreement"]) == (c["expect_final"], c["expect_source"], c["expect_disagreement"])
        rows.append({"id": c["id"], "ok": ok, "got": (r["final"], r["source"], r["disagreement"])})
    return rows


def main(path: str) -> int:
    data = json.loads((HERE / path).read_text())
    rr = run_response(data.get("response_cases", []))
    ir = run_interp(data.get("interpretation_cases", []))
    for name, rows in (("response", rr), ("interpretation", ir)):
        if rows:
            print(f"{name}: {sum(r['ok'] for r in rows)}/{len(rows)} as expected")
            for r in rows:
                if not r["ok"]:
                    print("  MISS", r)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "seam_cases.json"))
