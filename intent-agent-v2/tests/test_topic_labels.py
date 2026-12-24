"""Topic labels and the two trigger changes of iteration 5b."""
from src.application.signal_adapters import handoff_signal_dict_from_lead
from src.signals.extractor import LeadSignalExtractor
from src.signals.topic_labels import ALL_LABELS, topic_labels

X = LeadSignalExtractor()


def _d(text):
    return handoff_signal_dict_from_lead(X.extract(text), text)


def test_labels_are_sorted_unique_known_and_empty_for_empty_text() -> None:
    assert topic_labels("") == () and topic_labels(None) == ()
    got = topic_labels("Do you hold SOC 2? We use HubSpot and have 5,000 employees.")
    assert list(got) == sorted(set(got)) and set(got) <= ALL_LABELS
    assert {"certification_question", "crm_present", "enterprise_scale"} <= set(got)


def test_numbers_are_read_the_way_the_fact_extractor_reads_them() -> None:
    assert "inbound_volume_high" in topic_labels("We get 800 inbound leads a month.")
    assert "inbound_volume_low" in topic_labels("We get 40 inquiries a month.")
    assert "crm_absent" in topic_labels("We don't have a CRM yet.") and "crm_present" not in topic_labels("We don't have a CRM yet.")


def test_a_dated_delivery_guarantee_is_a_commitment_demand_but_a_capability_question_is_not() -> None:
    assert _d("Can you guarantee a rollout within two weeks?")["commitment_demand"] is True
    assert _d("Please promise we can go live in ten days.")["commitment_demand"] is True
    assert _d("Can you guarantee a lift in conversion?")["commitment_demand"] is False
    assert _d("Could you tell me how long implementation takes?")["commitment_demand"] is False


def test_a_pricing_model_question_is_pricing_interest_not_negotiation() -> None:
    d = _d("Do you charge per lead, per user, or based on usage?")
    assert d["pricing_discussion"] is True and d["pricing_negotiation"] is False


def test_security_and_accountability_labels_do_not_open_a_handoff() -> None:
    for text in ("Do you have SOC 2 Type II certification?", "Who is accountable if the agent gives bad recommendations?"):
        d = _d(text)
        assert not d["commitment_demand"] and not d["contract_legal_ask"] and not d["pricing_negotiation"] and not d["human_request"]


def test_ready_to_sign_is_a_buying_signal_unless_negated() -> None:
    from src.signals.extractor import detect_buying_signal as b
    assert b("Honestly, I'm ready to sign today.") and b("We're ready to buy.")
    assert not b("We are not ready to sign anything yet.") and not b("I'm not really ready to buy.")
