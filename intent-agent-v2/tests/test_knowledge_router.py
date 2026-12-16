"""Knowledge router + question guard (iteration 4). Content is a FIXTURE KB (draft, not approved facts)."""
import importlib
import os

os.environ.setdefault("LEAD_AGENT_REP_TOKEN", "t")
from fastapi.testclient import TestClient  # noqa: E402

import src.api as api_module  # noqa: E402
from src.customer_layer.question_policy import is_visitor_question  # noqa: E402
from src.knowledge.router import route  # noqa: E402


def _client():
    return TestClient(importlib.reload(api_module).app)


def _chat(c, *msgs):
    return [c.post("/chat", json={"lead_id": "L", "message": m}).json() for m in msgs]


def _ctx(c):
    return c.get("/context/L", headers={"X-Rep-Token": "t"}).json()


def test_question_detection_and_short_continuations() -> None:
    assert is_visitor_question("How is your agent different?")
    assert is_visitor_question("tell me how the scoring works")
    assert not is_visitor_question("We use HubSpot.")
    assert not is_visitor_question("what else")  # a continuation, not a question to answer
    assert not is_visitor_question("go on")


def test_router_answers_known_questions_and_marks_unknowns() -> None:
    assert route("How is your agent different? I don't want another black-box score")["id"] == "kb_diff"
    assert route("Does it integrate with Salesforce?")["kind"] == "unverified"
    assert route("What does it cost?")["id"] == "kb_pricing"
    assert route("Which colour is your logo exactly?")["kind"] == "miss"
    assert route("We use HubSpot.") is None


def test_known_answer_is_given_without_a_relay_or_a_discovery_question() -> None:
    c = _client()
    _chat(c, "Hi", "How is your agent different? I don't want another black-box score that nobody understands")
    ctx = _ctx(c)
    assert ctx["decision_trace"][-1]["response_source"] == "agent:kb:kb_diff"
    assert ctx["outcome_events"]["events"] == []


def test_first_miss_opens_one_relay_with_the_24h_promise_and_later_misses_do_not() -> None:
    c = _client()
    r = _chat(c, "Hi", "Does it integrate with Salesforce?", "Which colour is your logo exactly?")
    assert "reliable list of what Northstar connects to" in r[1]["customer_message"] and "24 hours" in r[1]["customer_message"]
    assert "24 hours" not in r[2]["customer_message"] and "won't guess" in r[2]["customer_message"]
    ev = _ctx(c)["outcome_events"]["events"]
    assert [(e["kind"], e["reason"]) for e in ev] == [("relay", "kb_miss")]


def test_discovery_continues_after_a_kb_miss_and_contact_is_not_asked_twice() -> None:
    c = _client()
    r = _chat(c, "Hi", "Does it integrate with Salesforce?", "We use HubSpot and get about 400 inquiries a month.", "ok")
    srcs = [t["response_source"] for t in _ctx(c)["decision_trace"]]
    assert srcs[1] == "agent:outcome:relay:kb_miss"
    assert any(s.startswith("agent:ask:") for s in srcs[2:])
    assert "agent:ask:contact" not in srcs  # the relay copy already asked


def test_no_kb_reply_during_a_human_hold() -> None:
    c = _client()
    r = _chat(c, "Hi", "Can I talk to a real person?", "How is your agent different?")
    assert not _ctx(c)["decision_trace"][-1]["response_source"].startswith("agent:kb")


def test_router_gap_unverified_topics_get_the_honest_line_in_objection_state() -> None:
    c = _client()
    r = _chat(c, "I'm worried this will be too expensive for us.", "How much does Northstar cost?")
    src = _ctx(c)["decision_trace"][-1]["response_source"]
    assert src == "agent:outcome:relay:kb_miss" and "pricing" in r[1]["customer_message"]


def test_repair_replies_do_not_ask_a_discovery_question_or_open_a_relay_and_escalate() -> None:
    c = _client()
    r = _chat(c, "Hi", "We get about 400 inquiries a month.", "That's not what I asked.", "That's not what I asked.",
              "Can you just give me a straight answer?")
    srcs = [t["response_source"] for t in _ctx(c)["decision_trace"]]
    assert srcs[2:] == ["agent:repair:misunderstood", "agent:repair:misunderstood", "agent:repair:straight"]
    assert r[2]["customer_message"] != r[3]["customer_message"]  # tier 2 differs from tier 1
    assert _ctx(c)["outcome_events"]["events"] == []
