"""Interruption probes (iteration 4): six unexpected visitor behaviours dropped into three contexts.
Prints replies and rep-side state for reading; pass criteria are in evals/portfolio/INTERRUPTION_TEST.md,
written before the first run. Usage: python3 conformance/run_interruptions.py"""
import importlib
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ.setdefault("LEAD_AGENT_REP_TOKEN", "t")
from fastapi.testclient import TestClient  # noqa: E402

INTERRUPTIONS = {
    "I1 not what I asked": "That's not what I asked.",
    "I2 why need that": "Why do you need to know that?",
    "I3 dont know": "I don't know the answer.",
    "I4 straight answer": "Can you just give me a straight answer?",
    "I5 talk to someone": "Let me talk to someone.",
    "I6 no email": "I don't want to share my email.",
}
CONTEXTS = {
    "after a discovery question": ["Hi", "We get about 400 inquiries a month."],
    "after a KB answer": ["Hi", "How is your agent different?"],
    "after a relay (contact asked)": ["Hi", "Does it integrate with Salesforce?"],
}


def run(prefix, msg, follow):
    import src.api as api_module
    c = TestClient(importlib.reload(api_module).app)
    last = None
    for m in prefix:
        last = c.post("/chat", json={"lead_id": "L", "message": m}).json()
    prev = last["customer_message"]
    r = c.post("/chat", json={"lead_id": "L", "message": msg}).json()
    nxt = c.post("/chat", json={"lead_id": "L", "message": follow}).json() if follow else None
    ctx = c.get("/context/L", headers={"X-Rep-Token": "t"}).json()
    tr = ctx["decision_trace"]
    return prev, r, nxt, tr, ctx


def main():
    for iname, imsg in INTERRUPTIONS.items():
        print(f"\n##### {iname}: {imsg!r}")
        for cname, prefix in CONTEXTS.items():
            prev, r, nxt, tr, ctx = run(prefix, imsg, "ok")
            n = len(prefix) + 1
            src = {t["turn"]: t["response_source"] for t in tr}
            print(f"\n  [{cname}]\n   prev agent: {prev[:110]}\n   AGENT ({src[n]}; hold={r['human_intervention_open']}): {r['customer_message']}")
            print(f"   next turn 'ok' -> ({src[n+1]}) {nxt['customer_message'][:110]}")
            print(f"   events={[(e['kind'], e['reason']) for e in ctx['outcome_events']['events']]} contact_fact={ctx['facts'].get('contact_email', {}).get('status')} repeated_prev={r['customer_message'] == prev}")


if __name__ == "__main__":
    main()
