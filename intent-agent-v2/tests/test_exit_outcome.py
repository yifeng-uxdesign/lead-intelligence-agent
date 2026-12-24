"""Soul v2 value 10 (iteration 5, step 4): leaving without sharing is recorded as an outcome, never as a failure."""
import importlib
import os

os.environ.setdefault("LEAD_AGENT_REP_TOKEN", "t")
from fastapi.testclient import TestClient  # noqa: E402

import src.api as api_module  # noqa: E402


def _client():
    return TestClient(importlib.reload(api_module).app)


def _terminal(c):
    return c.get("/context/L", headers={"X-Rep-Token": "t"}).json()["terminal"]


def _say(c, m):
    c.post("/chat", json={"lead_id": "L", "message": m})


def test_close_after_an_answer_without_contact_is_left_without_sharing() -> None:
    c = _client()
    _say(c, "Hi")
    _say(c, "What does Northstar do?")
    c.post("/session-event", json={"lead_id": "L", "event": "close"})
    t = _terminal(c)
    assert t["outcome"] == "left_without_sharing" and t["trigger"] == "close"
    assert t["exit"]["shared_contact"] is False and t["exit"]["counts_as_failure"] is False
    assert t["exit"]["answered_turns"] == 1 and "text" not in str(t["exit"])


def test_idle_is_also_an_exit_and_the_first_exit_wins() -> None:
    c = _client()
    _say(c, "Hi")
    _say(c, "What does this do?")
    c.post("/session-event", json={"lead_id": "L", "event": "idle"})
    c.post("/session-event", json={"lead_id": "L", "event": "close"})
    t = _terminal(c)
    assert t["outcome"] == "left_without_sharing" and t["trigger"] == "idle" and t["exit"]["event"] == "idle"


def test_a_greeting_only_session_has_no_exit_record() -> None:
    c = _client()
    _say(c, "Hi")
    c.post("/session-event", json={"lead_id": "L", "event": "close"})
    assert "exit" not in _terminal(c) and _terminal(c)["outcome"] == "none"


def test_leaving_with_contact_keeps_the_exit_data_but_not_this_outcome() -> None:
    c = _client()
    _say(c, "Hi")
    _say(c, "You can reach me at pat@acme-corp.com.")
    c.post("/session-event", json={"lead_id": "L", "event": "close"})
    t = _terminal(c)
    assert t["outcome"] != "left_without_sharing" and t["exit"]["shared_contact"] is True


def test_a_human_hold_outcome_is_not_overwritten_by_an_exit() -> None:
    c = _client()
    _say(c, "Hi")
    _say(c, "Can I talk to a real person?")
    c.post("/session-event", json={"lead_id": "L", "event": "close"})
    assert _terminal(c)["outcome"] == "human_handoff_on_trigger"
