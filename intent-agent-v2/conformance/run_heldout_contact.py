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
    replies = []
    for m in c["messages"]:
        if m.startswith("@"):
            client.post("/session-event", json={"lead_id": "L", "event": m[1:]})
            outbox += len(client.get("/outbox/L").json()["messages"])
        else:
            replies.append(client.post("/chat", json={"lead_id": "L", "message": m}).json()["customer_message"])
    ctx = client.get("/context/L", headers={"X-Rep-Token": "t"}).json()
    trace = ctx.get("decision_trace", [])
    # Iteration 5 step 3 (soul v2 CR-5): contact is asked only through the relay copy, after a recap. Count the asks
    # by reply text (the ask sentence), and check the recap names exactly the topics the rep's facts hold.
    ask_replies = [r for r in replies if "best email or phone" in r]
    facts = ctx.get("facts", {})
    stated = {k for k, v in facts.items() if v.get("status") == "stated"}
    recap_ok = all("I'll pass on" in r for r in ask_replies)
    if ask_replies:
        from src.domain.outcomes import RECAP_TOPICS
        last = ask_replies[-1]
        topics_in_reply = {lab for _, lab in RECAP_TOPICS if lab in last}
        expect_topics = {lab for fields, lab in RECAP_TOPICS if any(f in stated for f in fields)}
        recap_ok = recap_ok and topics_in_reply == expect_topics
    asked_contact = len(ask_replies)
    got = {
        "asked_contact": asked_contact,
        "recap_matches_facts": recap_ok if ask_replies else None,
        "asked_before_turn": min((i + 1 for i, r in enumerate(replies) if "best email or phone" in r), default=None),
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
