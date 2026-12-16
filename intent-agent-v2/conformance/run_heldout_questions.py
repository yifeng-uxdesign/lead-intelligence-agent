"""Report-only held-out for the question guard (iteration 4).

Usage: python3 conformance/run_heldout_questions.py
Prints: question turns answered with a discovery question (want 0), and statement turns that still got one.
"""
import importlib
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ.setdefault("LEAD_AGENT_REP_TOKEN", "t")

from fastapi.testclient import TestClient  # noqa: E402


def main():
    cases = json.load(open(os.path.join(os.path.dirname(__file__), "heldout_questions.json")))["cases"]
    import src.api as api_module
    q_turns = q_asked = s_turns = s_asked = answered = relayed = honest = false_relay = 0
    for c in cases:
        client = TestClient(importlib.reload(api_module).app)
        for m in c["messages"]:
            client.post("/chat", json={"lead_id": "L", "message": m})
        trace = client.get("/context/L", headers={"X-Rep-Token": "t"}).json()["decision_trace"]
        src_by_turn = {t["turn"]: str(t.get("response_source")) for t in trace}
        for t in c["question_turns"]:
            q_turns += 1
            src = src_by_turn.get(t, "")
            answered += src.startswith("agent:kb:")
            relayed += src.startswith("agent:outcome:relay:kb_miss")
            honest += src.startswith("agent:kb_")
            if src.startswith("agent:ask:"):
                q_asked += 1
                print(f"  ASKED ON QUESTION {c['id']} turn {t}: {c['messages'][t-1][:60]!r} -> {src_by_turn[t]}")
        for t in c["statement_turns"]:
            s_turns += 1
            s_asked += src_by_turn.get(t, "").startswith("agent:ask:")
            false_relay += src_by_turn.get(t, "").startswith("agent:outcome:relay")
    print(f"heldout_questions question_turns={q_turns} asked_on_question={q_asked} statement_turns={s_turns} asked_on_statement={s_asked}")
    print(f"  question turns: answered_from_kb={answered} first_miss_relay={relayed} later_honest_no_answer={honest} | false_relays_on_statements={false_relay}")


if __name__ == "__main__":
    main()
