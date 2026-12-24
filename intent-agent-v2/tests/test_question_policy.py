"""Discovery reply selector (iteration 3 step 2b)."""

from src.customer_layer.question_policy import (ACK_DECLINED, QUESTIONS, acknowledgement, next_question_field,
                                                select_discovery_reply)
from src.customer_layer.trust_state_machine import TrustState
from src.domain.lead_facts import STATUS_DECLINED, record_fact


def test_first_turn_and_empathy_states_do_not_get_a_question() -> None:
    assert select_discovery_reply({}, TrustState.CURIOSITY, 1) is None
    for st in (TrustState.HESITATION, TrustState.OBJECTION, TrustState.DECISION_READY, TrustState.COMMITMENT):
        assert select_discovery_reply({}, st, 3) is None


# Changed on purpose in iteration 5 step 3 (soul v2 CR-3, CR-5): the selector asks each discovery field once and never
# asks for contact; contact follows the contact gate (relay copy with a recap). The two tests below replaced
# "contact last, exactly once" and "contact not asked when stated or declined".
def test_asks_each_discovery_field_once_and_never_contact() -> None:
    m: dict = {}
    seen = []
    for t in range(2, 14):
        r = select_discovery_reply(m, TrustState.CURIOSITY, t)
        if r is None:
            break
        seen.append(r[1])
    # Iteration 5 step 5 (CR-6): an ask turn is followed by a "pace" turn, so the fields come on every other turn.
    assert [f for f in seen if f != "pace"] == ["crm", "inquiry_volume_band", "timeline", "budget", "who_decides",
                                                 "decision_process"]
    assert select_discovery_reply(m, TrustState.CURIOSITY, 40) is None


def test_selector_has_no_contact_question_in_any_state() -> None:
    import src.customer_layer.question_policy as qp
    assert not hasattr(qp, "CONTACT_QUESTION") and not hasattr(qp, "contact_question_due")
    for status in ("stated", "declined"):
        m: dict = {}
        for f in ("crm", "inquiry_volume_band", "timeline", "budget", "who_decides", "decision_process"):
            record_fact(m, f, "x", turn=1)
        record_fact(m, "contact_email", None if status == "declined" else "a@b.com", turn=2, status=status)
        assert select_discovery_reply(m, TrustState.CURIOSITY, 3) is None


def test_answered_declined_and_unknown_are_never_reasked() -> None:
    m: dict = {}
    record_fact(m, "crm", "present", turn=1)
    record_fact(m, "inquiry_volume_band", None, turn=1, status=STATUS_DECLINED)
    assert next_question_field(m) == "timeline"
    record_fact(m, "company_size", 80, turn=2)
    assert "inquiry_volume_band" not in QUESTIONS or next_question_field(m) == "timeline"


def test_acknowledgement_only_repeats_what_the_visitor_said() -> None:
    m: dict = {}
    record_fact(m, "crm", "present", turn=2, evidence="We use HubSpot")
    record_fact(m, "crm_tool", "hubspot", turn=2, evidence="HubSpot")
    assert acknowledgement(m, 2) == "Thanks, I've noted that you use HubSpot."
    m4: dict = {}
    record_fact(m4, "inquiry_volume_band", "300_1000", turn=2)
    assert acknowledgement(m4, 2) == "Thanks, I've noted roughly 300 to 1,000 inquiries a month."
    m2: dict = {}
    record_fact(m2, "budget", None, turn=3, status=STATUS_DECLINED)
    assert acknowledgement(m2, 3) == ACK_DECLINED
    m3: dict = {}
    record_fact(m3, "crm_tool", "x; drop table", turn=2)
    record_fact(m3, "crm", "present", turn=2)
    assert "drop" not in acknowledgement(m3, 2)


def test_why_do_you_ask_gets_an_explanation_not_a_new_question() -> None:
    from src.customer_layer.question_policy import PURPOSE_EXPLANATION
    r = select_discovery_reply({}, TrustState.CURIOSITY, 3, "Why do you need to know that?")
    assert r[0] == PURPOSE_EXPLANATION and "?" not in r[0] and "skip" in r[0]
    assert not any(q in r[0] for q in QUESTIONS.values())
