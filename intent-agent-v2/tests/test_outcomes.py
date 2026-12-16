"""Outcome events (iteration 3 step 3): relay, qualified, disqualified, the 24-hour clock."""

import importlib

import pytest
from fastapi.testclient import TestClient

from src.customer_layer import outcome_copy
from src.domain import outcomes
from src.domain.outcomes import detect_leave_intent

REP = {"X-Rep-Token": "t"}


@pytest.fixture
def api(monkeypatch):
    monkeypatch.setenv("LEAD_AGENT_REP_TOKEN", "t")
    import src.api as m
    return TestClient(importlib.reload(m).app)


def chat(c, msg, lead="L"):
    return c.post("/chat", json={"lead_id": lead, "message": msg}).json()


def test_leave_cues_are_narrow() -> None:
    assert detect_leave_intent("I have to go now")
    assert detect_leave_intent("I'll come back later")
    assert detect_leave_intent("gotta run")
    for t in ("We have to go through procurement first", "We go live next quarter", "I have to go over the numbers"):
        assert detect_leave_intent(t) is None, t


def test_relay_copy_promises_24_hours_only_in_relay_and_only_kept_when_contact_is_possible() -> None:
    for r in ("unsure_after_questions", "ready_to_sign_signals_missing", "leave_intent"):
        with_c = outcome_copy.relay_copy(r, has_contact=True)
        no_c = outcome_copy.relay_copy(r, has_contact=False)
        assert "within 24 hours" in with_c and "within 24 hours" in no_c
        assert "Once you share how to reach you" in no_c and "optional" in no_c
    assert "24" not in outcome_copy.QUALIFIED_COPY and "24" not in outcome_copy.DISQUALIFIED_COPY


def test_disqualified_copy_is_honest_soft_and_contact_is_optional() -> None:
    t = outcome_copy.DISQUALIFIED_COPY.lower()
    assert "may not be the right fit" in t and "come back" in t and "optional" in t


def test_relay_flow_clock_starts_at_contact_and_overdue_is_flagged(api, monkeypatch) -> None:
    t = [1000.0]
    monkeypatch.setattr(outcomes, "now", lambda: t[0])
    chat(api, "Tell me about it")
    body = chat(api, "I have to go now. Can you send me something later?")
    assert "within 24 hours" in body["customer_message"] and "optional" in body["customer_message"]
    ev = api.get("/context/L", headers=REP).json()["outcome_events"]
    assert ev["relay"]["due_at"] is None  # no contact yet, nothing promised that could be kept
    assert api.get("/rep/overdue", headers=REP).json()["overdue"] == []
    t[0] = 2000.0
    chat(api, "Sure, it's sam@acmecorp.com")
    ev = api.get("/context/L", headers=REP).json()["outcome_events"]
    assert ev["relay"]["due_at"] == 2000.0 + 24 * 3600
    t[0] = 2000.0 + 24 * 3600 - 1
    assert api.get("/rep/overdue", headers=REP).json()["overdue"] == []
    t[0] = 2000.0 + 24 * 3600 + 60
    late = api.get("/rep/overdue", headers=REP).json()["overdue"]
    assert late[0]["lead_id"] == "L" and late[0]["overdue_by_seconds"] == 60
    r = api.post("/rep/action", headers=REP, json={"lead_id": "L", "action": "followed_up"})
    assert r.status_code == 200
    assert api.get("/rep/overdue", headers=REP).json()["overdue"] == []
    assert api.post("/rep/action", headers=REP, json={"lead_id": "L", "action": "followed_up"}).status_code == 400


def test_overdue_endpoint_is_rep_only(api) -> None:
    assert api.get("/rep/overdue").status_code in (401, 403, 503)


def test_human_request_wins_over_relay_and_nothing_is_decided_during_a_hold(api) -> None:
    chat(api, "Hi")
    chat(api, "Can I talk to a real person?")
    chat(api, "I have to go now.")
    assert api.get("/context/L", headers=REP).json()["outcome_events"]["events"] == []


def test_each_kind_fires_once_and_trace_reports_handoff_type(api) -> None:
    chat(api, "Hi")
    chat(api, "I have to go now.")
    chat(api, "I need to run, bye.")
    ctx = api.get("/context/L", headers=REP).json()
    assert [e["kind"] for e in ctx["outcome_events"]["events"]] == ["relay"]
    assert ctx["decision_trace"][1]["handoff_type"] == "relay" and ctx["decision_trace"][2]["handoff_type"] == "relay"
    assert ctx["terminal"]["outcome"] == "none"  # relay is not terminal: the agent keeps conversing


def test_qualified_and_disqualified_are_terminal_and_not_double_counted(api) -> None:
    chat(api, "We're based in Japan and use HubSpot.")
    ctx = api.get("/context/L", headers=REP).json()
    assert ctx["terminal"]["outcome"] == "disqualified" and ctx["terminal"]["reached_at_turn"] == 1
    chat(api, "I have to go now.")
    assert [e["kind"] for e in api.get("/context/L", headers=REP).json()["outcome_events"]["events"]] == ["disqualified"]
    for m in ["Hi", "We use Salesforce and get about 400 inquiries a month.",
              "Budget is approved and we want to go live this quarter.",
              "I make the call myself. We would do a demo, then a pilot.", "Reach me at sam@acmecorp.com"]:
        chat(api, m, lead="Q")
    ctx = api.get("/context/Q", headers=REP).json()
    assert ctx["terminal"]["outcome"] == "qualified_handed_to_rep"
    assert ctx["decision_trace"][-1]["handoff_type"] == "qualified"


def test_rep_task_carries_evidence_and_24h_sla() -> None:
    from src.orchestrator import build_default_dependencies, run_turn
    store, extractor, engine, rep_engine, manager, machine, queue = build_default_dependencies()
    kw = dict(store=store, signal_extractor=extractor, customer_engine=engine, rep_engine=rep_engine,
              handoff_manager=manager, mode_machine=machine, rep_online=False)
    run_turn(lead_id="T", raw_message="We use HubSpot, 300 inquiries a month.", **kw)
    run_turn(lead_id="T", raw_message="I need to run, bye.", **kw)
    tasks = []
    while queue.size():
        tasks.append(queue.dequeue())
    relay = [t for t in tasks if t.payload.get("handoff_type") == "relay"]
    assert len(relay) == 1
    p = relay[0].payload
    assert p["sla_minutes"] == 1440 and p["facts"]["crm"]["value"] == "present"
    assert p["evidence"] and p["qualification"]["outcome"] == "uncertain"
    # disqualified is an outcome, not a handoff: nothing is queued for it
    run_turn(lead_id="D", raw_message="We're based in Japan and use HubSpot.", **kw)
    assert queue.size() == 1 and queue.dequeue().payload["trigger_type"] == "competitor_mention"
