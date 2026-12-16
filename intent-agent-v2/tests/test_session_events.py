"""Leave signals (iteration 3, step 4): idle relays once, close only tells the rep."""
import os

os.environ.setdefault("LEAD_AGENT_REP_TOKEN", "t")
from fastapi.testclient import TestClient  # noqa: E402

import importlib  # noqa: E402
import src.api as api_module  # noqa: E402


def _client():
    return TestClient(importlib.reload(api_module).app)


def _ctx(c):
    return c.get("/context/L", headers={"X-Rep-Token": "t"}).json()


def test_unknown_event_is_rejected_and_unknown_lead_is_a_noop() -> None:
    c = _client()
    assert c.post("/session-event", json={"lead_id": "L", "event": "boom"}).status_code == 400
    assert c.post("/session-event", json={"lead_id": "nobody", "event": "idle"}).json()["recorded"] is False


def test_idle_relays_once_and_stages_message_without_a_question() -> None:
    c = _client()
    c.post("/chat", json={"lead_id": "L", "message": "Hi"})
    c.post("/chat", json={"lead_id": "L", "message": "What does this do?"})
    r1 = c.post("/session-event", json={"lead_id": "L", "event": "idle"}).json()
    r2 = c.post("/session-event", json={"lead_id": "L", "event": "idle"}).json()
    assert r1["task"] == "relay:leave_intent" and r2["task"] is None
    msgs = c.get("/outbox/L").json()["messages"]
    assert len(msgs) == 1 and "?" not in msgs[0]["message"] and "24 hours" in msgs[0]["message"]


def test_close_tells_rep_once_and_never_messages_the_visitor() -> None:
    c = _client()
    c.post("/chat", json={"lead_id": "L", "message": "Hi"})
    c.post("/chat", json={"lead_id": "L", "message": "What does this do?"})
    assert c.post("/session-event", json={"lead_id": "L", "event": "close"}).json()["task"] == "session_closed"
    assert c.post("/session-event", json={"lead_id": "L", "event": "close"}).json()["task"] is None
    assert c.get("/outbox/L").json()["messages"] == []
    assert _ctx(c)["outcome_events"]["events"] == []


def test_idle_is_ignored_during_a_human_hold() -> None:
    c = _client()
    c.post("/chat", json={"lead_id": "L", "message": "Hi"})
    c.post("/chat", json={"lead_id": "L", "message": "Can I talk to a real person?"})
    assert c.post("/session-event", json={"lead_id": "L", "event": "idle"}).json()["task"] is None
    assert c.get("/outbox/L").json()["messages"] == []


def test_session_events_are_rep_only() -> None:
    c = _client()
    c.post("/chat", json={"lead_id": "L", "message": "Hi"})
    assert "session_events" not in str(c.post("/chat", json={"lead_id": "L", "message": "ok"}).json())
