"""Report-only held-out for outcome events (iteration 3, step 3).

Plays each scripted conversation through the real API and compares the rep-side
``outcome_events`` (kind, reason, first turn) with the labels written before the rules.
Usage: python3 conformance/run_heldout_outcomes.py
"""
import importlib
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ.setdefault("LEAD_AGENT_REP_TOKEN", "t")

from fastapi.testclient import TestClient  # noqa: E402


def main():
    path = os.path.join(os.path.dirname(__file__), "heldout_outcomes.json")
    cases = json.load(open(path))["cases"]
    import src.api as api_module
    ok = false_relay = 0
    for c in cases:
        client = TestClient(importlib.reload(api_module).app)
        for m in c["messages"]:
            client.post("/chat", json={"lead_id": "L", "message": m})
        ctx = client.get("/context/L", headers={"X-Rep-Token": "t"}).json()
        got = [{"turn": e["turn"], "kind": e["kind"], "reason": e["reason"]}
               for e in ctx.get("outcome_events", {}).get("events", [])]
        if got == c["expected"]:
            ok += 1
        else:
            print(f"  FAIL {c['id']}: expected {c['expected']} got {got}")
        if any(e["kind"] == "relay" for e in got) and not any(e["kind"] == "relay" for e in c["expected"]):
            false_relay += 1
    print(f"heldout_outcomes  cases={len(cases)} pass={ok}/{len(cases)} false_relays={false_relay}")


if __name__ == "__main__":
    main()
