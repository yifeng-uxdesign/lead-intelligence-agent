"""Conversation memory rules R39, R40, R43 and the rule-based fact extractor."""

from src.domain.lead_facts import (CONFLICT, IGNORED, NEW, UNCHANGED, UPDATED, STATUS_DECLINED,
                                   STATUS_UNKNOWN, facts_snapshot, record_fact, stated_value)
from src.signals.fact_extractor import extract_facts


def test_every_value_carries_source_turn_evidence() -> None:
    m: dict = {}
    assert record_fact(m, "budget", "has_budget", turn=3, evidence="we have budget") == NEW
    f = facts_snapshot(m)["budget"]
    assert (f["source"], f["turn"], f["evidence"]) == ("customer_stated", 3, "we have budget")


def test_declined_and_unknown_never_erase_a_stated_value() -> None:
    m: dict = {}
    record_fact(m, "timeline", "within_6_months", turn=1, evidence="this quarter")
    assert record_fact(m, "timeline", None, turn=2, status=STATUS_DECLINED) == IGNORED
    assert record_fact(m, "timeline", None, turn=3, status=STATUS_UNKNOWN) == IGNORED
    assert stated_value(m, "timeline") == "within_6_months"


def test_conflict_keeps_history_and_flags() -> None:
    m: dict = {}
    record_fact(m, "company_size", "50", turn=1, evidence="50 people")
    assert record_fact(m, "company_size", "50", turn=2, evidence="50") == UNCHANGED
    assert record_fact(m, "company_size", "500", turn=4, evidence="500 people") in (CONFLICT, UPDATED)
    f = facts_snapshot(m)["company_size"]
    assert f["value"] == "500" and f["history"] and f["conflict"] is True


def test_extractor_reads_statements_not_questions() -> None:
    got = {f.field: f for f in extract_facts("We use HubSpot and get about 200 inquiries a month.")}
    assert got["crm"].value == "present" and got["inquiry_volume_band"].value == "150_300"
    assert "Hub" in got["crm"].evidence
    assert not [f for f in extract_facts("Do you integrate with Salesforce?") if f.field == "crm"]


def test_extractor_email_is_not_split_by_sentence_rules() -> None:
    got = {f.field: f for f in extract_facts("Reach me at jo@acme.com please.")}
    assert "contact_email" in got or any("email" in k for k in got)


def test_named_non_answers_close_their_own_field() -> None:
    got = {f.field: f.status for f in extract_facts("Not sure about budget yet.")}
    assert got["budget"] == "unknown"
    got = {f.field: f.status for f in extract_facts("I'd rather not say how many inquiries we get.")}
    assert got["inquiry_volume_band"] == "declined"
    assert not extract_facts("We have budget approved.") or all(f.status == "stated" for f in extract_facts("We have budget approved."))
