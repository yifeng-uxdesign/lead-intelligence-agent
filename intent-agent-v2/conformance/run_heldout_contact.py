"""Report-only held-out for contact capture and leave signals (iteration 3, step 4).

Messages starting with '@' are session events ('@idle', '@close'); the rest are chat turns.
Usage: python3 conformance/run_heldout_contact.py
"""
import importlib
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ.setdefault("LEAD_AGENT_REP_TOKEN", "t")

from fastapi.testclient import TestClient  # noqa: E402


def run_case(c):
    import src.api as api_module
    client = TestClient(importlib.reload(api_module).app)
    outbox = 0
    for m in c["messages"]:
        if m.startswith("@"):
            client.post("/session-event", json={"lead_id": "L", "event": m[1:]})
            outbox += len(client.get("/outbox/L").json()["messages"])
        else:
            client.post("/chat", json={"lead_id": "L", "message": m})
    ctx = client.get("/context/L", headers={"X-Rep-Token": "t"}).json()
    trace = ctx.get("decision_trace", [])
    asked = [t.get("response_source") for t in trace]
    asked_contact = sum(1 for a in asked if a == "agent:ask:contact")
    non_contact_asks = [i for i, a in enumerate(asked) if str(a).startswith("agent:ask:") and a != "agent:ask:contact"]
    contact_i = [i for i, a in enumerate(asked) if a == "agent:ask:contact"]
    got = {
        "asked_contact": asked_contact,
        "contact_asked_last": bool(contact_i) and all(i > max(non_contact_asks or [-1]) for i in contact_i),
        "events": [{"kind": e["kind"], "reason": e["reason"]} for e in ctx["outcome_events"]["events"]],
        "outbox": outbox,
        "rep_tasks": [e["task"] for e in ctx.get("session_events", []) if e["task"]],
    }
    return got


def main():
    cases = json.load(open(os.path.join(os.path.dirname(__file__), "heldout_contact.json")))["cases"]
    ok = 0
    for c in cases:
        got = run_case(c)
        bad = {k: (v, got.get(k)) for k, v in c["expect"].items() if got.get(k) != v}
        if not bad:
            ok += 1
        else:
            print(f"  FAIL {c['id']}: expected/got {bad}")
    print(f"heldout_contact  cases={len(cases)} pass={ok}/{len(cases)}")


if __name__ == "__main__":
    main()
