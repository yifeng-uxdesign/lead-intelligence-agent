"""Report-only metrics for the reply selector (iteration 3, step 2b).

Plays each scripted visitor conversation through the real API and measures, from the
replies actually sent (customer-visible text, classified by keyword, independent of the
selector's own bookkeeping):

- generic_when_askable: the agent answered itself (not a holding reply) with no question
  about a qualification field, while at least one askable field was still unanswered
  (rep-side ``qualification.next_field`` ignoring contact). Turn 1 is excluded (a greeting).
- reasked: the reply asks about a field the visitor had already answered, declined or
  marked unknown.
- loop_breakers: replies that are one of the generic loop-breaker menus.

Usage: python3 conformance/run_heldout_replies.py
"""
import importlib
import json
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ.setdefault("LEAD_AGENT_REP_TOKEN", "t")

from fastapi.testclient import TestClient  # noqa: E402

from src.customer_layer.fallback_variants import LOOP_BREAKERS  # noqa: E402

FIELD_PATTERNS = {
    "crm": r"\bcrm\b|system.{0,30}(?:track|leads)|track.{0,30}leads",
    "inquiry_volume_band": r"how many (?:inquiries|enquiries|leads)|inquiries (?:come|each|a)|volume",
    "timeline": r"time ?frame|timeline|how soon|when.{0,20}(?:start|go live)",
    "budget": r"\bbudget\b",
    "who_decides": r"who else|involved in a decision|up to you",
    "decision_process": r"\bprocess\b.{0,40}(?:look|usually)|how do you (?:usually )?(?:evaluate|decide)",
}


def asked_fields(text):
    return {f for f, p in FIELD_PATTERNS.items() if re.search(p, text, re.I)}


def main():
    path = os.path.join(os.path.dirname(__file__), "heldout_replies.json")
    convs = json.load(open(path))["conversations"]
    import src.api as api_module
    tot = dict(turns=0, agent_turns=0, askable_turns=0, generic=0, reasked=0, loop_breakers=0, asked_total=0)
    for c in convs:
        client = TestClient(importlib.reload(api_module).app)
        for i, msg in enumerate(c["messages"], 1):
            before = client.get("/context/L", headers={"X-Rep-Token": "t"}).json() if i > 1 else {}
            answered_before = set(before.get("facts", {}).keys())
            body = client.post("/chat", json={"lead_id": "L", "message": msg}).json()
            ctx = client.get("/context/L", headers={"X-Rep-Token": "t"}).json()
            reply = body["customer_message"]
            tot["turns"] += 1
            src_tag = ctx["decision_trace"][-1]["response_source"]
            if not str(src_tag).startswith("agent"):
                continue
            tot["agent_turns"] += 1
            if reply in LOOP_BREAKERS:
                tot["loop_breakers"] += 1
            asked = asked_fields(reply)
            tot["asked_total"] += len(asked)
            aq = [f for f in asked if f in answered_before or f in ctx.get("facts", {})]
            # a field answered *this* turn and asked this turn is also a re-ask
            tot["reasked"] += len(aq)
            nf = ctx.get("qualification", {}).get("next_field")
            askable = nf not in (None, "contact") and i > 1
            if askable:
                tot["askable_turns"] += 1
                if not asked:
                    tot["generic"] += 1
    print("heldout_replies", json.dumps(tot))


if __name__ == "__main__":
    main()
