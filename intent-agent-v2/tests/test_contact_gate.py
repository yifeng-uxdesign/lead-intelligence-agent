"""Soul v2 CR-5 (iteration 5, step 3): contact is asked only through the gate, after a recap.

The gate opens when the agent offers a person (every other criterion is met, or it cannot answer), the visitor asks
for something to be sent, or the visitor wants to leave. It is closed during a hold and after a decline.
"""
import importlib
import os

os.environ.setdefault("LEAD_AGENT_REP_TOKEN", "t")
from fastapi.testclient import TestClient  # noqa: E402

import src.api as api_module  # noqa: E402
from src.customer_layer import outcome_copy  # noqa: E402
from src.domain import outcomes  # noqa: E402

ASK = "best email or phone"
FIT = ["Hi", "We use HubSpot, about 400 inquiries a month.", "Budget is approved, we want to go live this quarter.",
       "I decide myself. A demo then a pilot."]


def _run(messages):
    c = TestClient(importlib.reload(api_module).app)
    out = [c.post("/chat", json={"lead_id": "L", "message": m}).json()["customer_message"] for m in messages]
    ctx = c.get("/context/L", headers={"X-Rep-Token": "t"}).json()
    return out, ctx


def test_discovery_never_asks_for_contact() -> None:
    out, _ = _run(FIT[:3])
    assert not any(ASK in r for r in out)


def test_all_criteria_met_without_contact_offers_a_person_once_with_a_recap() -> None:
    out, ctx = _run(FIT + ["ok", "ok"])
    asks = [r for r in out if ASK in r]
    assert len(asks) == 1
    assert "I'll pass on what you've shared about your CRM" in asks[0]
    assert [e["reason"] for e in ctx["outcome_events"]["events"]] == ["fit_clear_needs_person"]


def test_recap_names_only_stated_topics() -> None:
    assert outcome_copy.recap(()) == "I'll pass on our conversation."
    assert outcome_copy.recap(("your CRM",)) == "I'll pass on what you've shared about your CRM."
    assert outcome_copy.recap(("your CRM", "your timeline", "who decides")) == (
        "I'll pass on what you've shared about your CRM, your timeline and who decides.")
    m: dict = {}
    from src.domain.lead_facts import record_fact
    record_fact(m, "crm", "present", turn=1)
    record_fact(m, "budget", None, turn=1, status="declined")  # declined is not a stated topic
    assert outcomes.recap_topics(m) == ("your CRM",)


def test_send_request_opens_the_gate_and_says_it_cannot_send_files() -> None:
    out, ctx = _run(["Hi", "We use HubSpot, about 400 inquiries a month.", "Please send me a summary of what we discussed."])
    assert ASK in out[-1] and "can't send files" in out[-1]
    assert [e["reason"] for e in ctx["outcome_events"]["events"]] == ["send_request"]


def test_no_ask_during_a_human_hold() -> None:
    out, ctx = _run(["Hi", "Can I talk to a real person?", "Please send me a summary of what we discussed."])
    assert not any(ASK in r for r in out) and ctx["outcome_events"]["events"] == []


def test_a_declined_contact_is_not_asked_again_by_the_gate() -> None:
    out, _ = _run(["Hi", "We use HubSpot, about 400 inquiries a month.", "I'd rather not share my email.",
                   "Please send me a summary of what we discussed."])
    assert not any(ASK in r for r in out) and "here whenever you need help" in out[-1]


def test_every_recap_variant_is_enumerated_for_the_static_audit() -> None:
    texts = set(outcome_copy.all_texts())
    for topics in (("your CRM",), ("your CRM", "your inquiry volume", "your timeline", "your budget", "who decides",
                                     "your decision process", "your region")):
        assert outcome_copy.relay_copy("fit_clear_needs_person", has_contact=False, topics=topics) in texts
