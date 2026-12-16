"""Report-only held-out for the router gap (iteration 4). Usage: python3 conformance/run_heldout_objection_questions.py"""
import importlib
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ.setdefault("LEAD_AGENT_REP_TOKEN", "t")
from fastapi.testclient import TestClient  # noqa: E402


def main():
    cases = json.load(open(os.path.join(os.path.dirname(__file__), "heldout_objection_questions.json")))["cases"]
    import src.api as api_module
    n = ok = 0
    for c in cases:
        client = TestClient(importlib.reload(api_module).app)
        states = {}
        for i, m in enumerate(c["messages"], 1):
            states[i] = client.post("/chat", json={"lead_id": "L", "message": m}).json()["trust_state"]
        tr = client.get("/context/L", headers={"X-Rep-Token": "t"}).json()["decision_trace"]
        src = {t["turn"]: str(t.get("response_source")) for t in tr}
        for t in c["question_turns"]:
            n += 1
            good = src[t].startswith("agent:kb") or src[t] == "agent:outcome:relay:kb_miss" or src[t].startswith("holding:")
            ok += good
            if not good:
                print(f"  FAIL {c['id']} turn {t} [{states[t]}]: {c['messages'][t-1][:60]!r} -> {src[t]}")
    print(f"heldout_objection_questions question_turns={n} answered_or_honest={ok}/{n}")


if __name__ == "__main__":
    main()
