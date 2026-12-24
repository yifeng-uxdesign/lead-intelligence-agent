"""Soul v2 value 3 and CR-4 (iteration 5, step 1): a declined or ignored contact ask is never repeated.

A decline closes that question only. The relay and idle copy then acknowledge it and say the agent is there
whenever the visitor needs help, with no re-ask and no 24-hour promise (nobody can follow up without a channel).
"""
import importlib
import os

os.environ.setdefault("LEAD_AGENT_REP_TOKEN", "t")
from fastapi.testclient import TestClient  # noqa: E402

import src.api as api_module  # noqa: E402
from src.customer_layer import outcome_copy  # noqa: E402

ASK = "best email or phone"
HERE = "here whenever you need help"


def _client():
    return TestClient(importlib.reload(api_module).app)


def _say(c, text):
    return c.post("/chat", json={"lead_id": "L", "message": text}).json()


def _reply(r):
    return r["customer_message"]


def test_leave_intent_after_a_decline_does_not_ask_again() -> None:
    c = _client()
    _say(c, "Hi")
    _say(c, "We use HubSpot and I would rather not share my email.")
    text = _reply(_say(c, "Thanks, I have to go now."))
    assert ASK not in text and "24 hours" not in text and HERE in text


def test_idle_after_a_decline_has_no_reprompt_and_no_promise() -> None:
    c = _client()
    _say(c, "Hi")
    _say(c, "We use HubSpot and I would rather not share my email.")
    c.post("/session-event", json={"lead_id": "L", "event": "idle"})
    msg = c.get("/outbox/L").json()["messages"][0]["message"]
    assert "24 hours" not in msg and "share how to reach you" not in msg and HERE in msg


def test_without_a_decline_the_first_relay_still_asks_once() -> None:
    c = _client()
    _say(c, "Hi")
    text = _reply(_say(c, "Thanks, I have to go now."))
    assert ASK in text and "24 hours" in text


def test_with_contact_the_relay_promise_is_unchanged() -> None:
    c = _client()
    _say(c, "Hi")
    _say(c, "You can reach me at pat@acme-corp.com.")
    text = _reply(_say(c, "Thanks, I have to go now."))
    assert "24 hours" in text and ASK not in text


def test_copy_functions_have_a_closed_variant_without_ask_or_promise() -> None:
    for reason in ("unsure_after_questions", "ready_to_sign_signals_missing", "leave_intent"):
        t = outcome_copy.relay_copy(reason, has_contact=False, contact_closed=True)
        assert ASK not in t and "24 hours" not in t and HERE in t
    t = outcome_copy.kb_miss_copy("I don't have that.", has_contact=False, contact_closed=True)
    assert ASK not in t and "24 hours" not in t and HERE in t
    t = outcome_copy.idle_copy(has_contact=False, contact_closed=True)
    assert "24 hours" not in t and HERE in t
