"""Qualification evaluator (iteration 3 step 2): owner criteria, R39."""

from src.domain.lead_facts import STATUS_DECLINED, record_fact
from src.domain.qualification import (DISQUALIFIED, KEY_FIXTURE_ACTIVE_CUSTOMER, QUALIFIED, UNCERTAIN,
                                      evaluate_qualification, next_field_to_ask)


def _full() -> dict:
    m: dict = {}
    for f, v in [("crm", "present"), ("inquiry_volume_band", "300_1000"), ("timeline", "within_6_months"),
                 ("budget", "has_budget"), ("who_decides", "self"), ("decision_process", "stated"),
                 ("contact_email", "a@acme.com")]:
        record_fact(m, f, v, turn=1, evidence=str(v))
    return m


def test_all_required_met_is_qualified_and_freemail_counts() -> None:
    m = _full()
    assert evaluate_qualification(m)["outcome"] == QUALIFIED
    record_fact(m, "contact_domain_type", "freemail", turn=1)
    assert evaluate_qualification(m)["outcome"] == QUALIFIED


def test_security_compliance_is_record_only() -> None:
    m = _full()
    assert "security_compliance" not in str(evaluate_qualification(m)["unmet"])


def test_declined_is_not_a_no_and_not_met() -> None:
    m = _full()
    m["facts"].pop("budget")
    record_fact(m, "budget", None, turn=2, status=STATUS_DECLINED)
    r = evaluate_qualification(m)
    assert r["outcome"] == UNCERTAIN and "budget" in r["unmet"] and not r["disqualifiers"]


def test_explicit_disqualifiers_carry_evidence() -> None:
    m = _full()
    record_fact(m, "region_group", "other", turn=3, evidence="based in Japan")
    r = evaluate_qualification(m)
    assert r["outcome"] == DISQUALIFIED and r["disqualifiers"][0]["id"] == "D-1"
    assert r["disqualifiers"][0]["evidence"] == "based in Japan" and r["disqualifiers"][0]["turn"] == 3


def test_vague_timeline_never_disqualifies() -> None:
    m = _full()
    m["facts"].pop("timeline")
    record_fact(m, "timeline", "none_stated", turn=2, evidence="just looking")
    r = evaluate_qualification(m)
    assert r["outcome"] == UNCERTAIN and not r["disqualifiers"]
    m["facts"].pop("timeline")
    record_fact(m, "timeline", "no_plan", turn=3, evidence="no plans to buy")
    assert evaluate_qualification(m)["outcome"] == DISQUALIFIED


def test_crm_absent_is_blocking_not_disqualifying() -> None:
    m = _full()
    m["facts"].pop("crm")
    record_fact(m, "crm", "absent", turn=2, evidence="no CRM")
    r = evaluate_qualification(m)
    assert r["outcome"] == UNCERTAIN and r["blocking"] == ["Q-2 crm"]


def test_fixture_active_customer_is_d4() -> None:
    m = _full()
    m[KEY_FIXTURE_ACTIVE_CUSTOMER] = True
    assert evaluate_qualification(m)["disqualifiers"][0]["id"] == "D-4"


def test_next_field_skips_answered_including_declined() -> None:
    m: dict = {}
    assert next_field_to_ask(m) == "crm"
    record_fact(m, "crm", "present", turn=1)
    record_fact(m, "inquiry_volume_band", None, turn=1, status=STATUS_DECLINED)
    assert next_field_to_ask(m) == "timeline"
    assert next_field_to_ask(_full()) is None
