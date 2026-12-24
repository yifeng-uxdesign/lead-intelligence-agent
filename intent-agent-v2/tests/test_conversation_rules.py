"""Soul v2 conversation rules CR-1, CR-2, CR-6, CR-7 (iteration 5, step 5)."""
import importlib
import os

os.environ.setdefault("LEAD_AGENT_REP_TOKEN", "t")
from fastapi.testclient import TestClient  # noqa: E402

import src.api as api_module  # noqa: E402
from src.customer_layer.question_policy import PACE_LINES, QUESTIONS, WHY, select_discovery_reply  # noqa: E402
from src.customer_layer.trust_state_machine import TrustState  # noqa: E402
from src.knowledge.router import route  # noqa: E402

OPENING_TOPICS = ("What does Northstar do?", "How is it different?", "When does a person step in?")


def _run(messages):
    c = TestClient(importlib.reload(api_module).app)
    out = [c.post("/chat", json={"lead_id": "L", "message": m}).json()["customer_message"] for m in messages]
    ctx = c.get("/context/L", headers={"X-Rep-Token": "t"}).json()
    return out, ctx


def test_cr1_opening_introduces_the_product_says_it_is_an_ai_and_offers_three_answerable_topics() -> None:
    out, _ = _run(["Hi"])
    first = out[0]
    assert "AI assistant" in first and "What can I help you with" in first
    for q in OPENING_TOPICS:
        assert q in first
        r = route(q)
        assert r is not None and r["kind"] == "answer", f"opening topic is not answerable from the KB: {q}"
    assert not any(w in first.lower() for w in ("buy now", "limited", "act now", "sign up today"))


def test_cr6_an_ask_turn_is_followed_by_a_non_ask_turn() -> None:
    m: dict = {}
    seen = []
    for t in range(2, 13):
        r = select_discovery_reply(m, TrustState.CURIOSITY, t)
        assert r is not None
        seen.append(r[1])
    assert "pace" in seen and all(not (a != "pace" and b != "pace") for a, b in zip(seen, seen[1:])), seen
    assert [f for f in seen if f != "pace"] == ["crm", "inquiry_volume_band", "timeline", "budget", "who_decides",
                                                 "decision_process"]


def test_cr6_the_pacing_reply_hands_the_turn_to_the_visitor_without_a_target_question() -> None:
    m: dict = {}
    select_discovery_reply(m, TrustState.CURIOSITY, 2)
    text, field = select_discovery_reply(m, TrustState.CURIOSITY, 3)
    assert field == "pace" and text in PACE_LINES
    assert not any(q in text for q in QUESTIONS.values())


def test_cr7_every_discovery_question_has_a_one_sentence_reason_and_why_gets_it() -> None:
    assert set(WHY) == set(QUESTIONS)
    for f, w in WHY.items():
        assert w.count(".") == 1 and len(w) < 140, (f, w)
    m: dict = {}
    _, field = select_discovery_reply(m, TrustState.CURIOSITY, 2)
    reply, f2 = select_discovery_reply(m, TrustState.CURIOSITY, 3, "Why do you need to know that?")
    assert f2 == "purpose" and WHY[field] in reply and "skip" in reply and "?" not in reply


def test_cr2_a_regions_answer_asks_which_country_once_when_it_improves_the_answer() -> None:
    out, _ = _run(["Hi", "What does Northstar do?", "Does it work in other regions?"])
    assert "Which country are you in?" in out[-1]
    out2, _ = _run(["Hi", "What does Northstar do?", "Does it work in other regions?", "We're in Germany.",
                    "Does it work in other regions?"])
    assert "Which country are you in?" not in out2[-1]
    _, ctx3 = _run(["Hi", "What does Northstar do?", "Does it work in other regions?", "We're in Germany."])
    assert ctx3["facts"]["region_group"]["status"] == "stated"
