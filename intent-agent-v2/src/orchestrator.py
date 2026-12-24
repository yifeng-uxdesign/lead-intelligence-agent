"""Top-level orchestration: customer path, rep path, and mode transitions.

Domain rules (SLA, triggers) live in ``domain.trigger_catalog``.
Signal shaping lives in ``application.signal_adapters``.
Persisted session keys live in ``domain.session_state``.

**Fit evaluation (soul.md — conflict hierarchy priority 2):**
``run_customer_response_path`` calls ``fit_summary()`` before invoking
``CustomerBehaviorEngine.generate_response()``. This ensures ``fit_confirmed``
is always sourced from structured fit evaluation — never assumed from trust
state or buying signal alone. The evaluation result gates the
``_decision_ready_bridge`` in the behavior engine, enforcing soul.md priority 2
("do not harm the prospect's interest") at the orchestration layer.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from types import MappingProxyType
from typing import Any, Dict, Final, List, Mapping, Optional, Tuple

from src.application.signal_adapters import (
    handoff_signal_dict_from_lead,
    lead_signals_to_trust_signals,
)
from src.clients.sierra.fit_criteria import FitCriteria, fit_summary
from src.collaboration.handoff_manager import HandoffManager
from src.collaboration.mode_state_machine import CollaborationMode, ModeStateMachine
from src.core.handoff_queue import HandoffQueue
from src.core.lead_context import LeadContext
from src.collaboration.delivery_policy import DeliveryStatus, authorize_delivery
from src.core.memory_store import MemoryStore
from src.customer_layer.behavior_engine import CustomerBehaviorEngine
from src.customer_layer.fallback_variants import loop_breaker
from src.customer_layer.holding_responses import holding_copy_id, holding_response
from src.customer_layer.trust_state_machine import TrustState, TrustStateMachine
from src.domain.decision_trace import (
    INTERVENTION_ALREADY_OPEN,
    INTERVENTION_CARRIED_OVER,
    INTERVENTION_NONE,
    INTERVENTION_OPENED,
    DecisionTrace,
    TriggerHit,
    handoff_type_for,
    outcome_for_delivery_status,
)
from src.domain.session_state import (
    KEY_TURN_COUNT,
    KEY_COLLABORATION_MODE,
    KEY_LAST_BASE_RESPONSE,
    KEY_HOLDING_FOLLOW_UPS,
    KEY_REPEAT_STREAK,
    append_decision_trace,
    update_terminal,
    record_exit,
    discard_relay_drafts,
    first_open_human_trigger,
    KEY_OUTBOX,
    has_open_human_intervention,
    hydrate_mode_machine,
    hydrate_trust_machine,
    next_turn_number,
    open_intervention,
    persist_collaboration_mode,
    persist_last_trigger,
    persist_trust_state,
    record_rep_notice,
    stage_relay_draft,
)
from src.domain.trigger_catalog import HandoffTriggerType, TriggerClass, rep_brief_key_for_handoff
from src.rep_layer.rep_assist_engine import AlertBrief, RepAssistEngine
from src.customer_layer import outcome_copy
from src.customer_layer.opening import OPENING, is_greeting
from src.customer_layer.question_policy import is_why_asked, next_question_field, select_discovery_reply
from src.domain import outcomes
from src.knowledge import router as knowledge_router
from src.customer_layer import repair
from src.customer_layer.question_policy import SELECTOR_STATES
from src.domain.qualification import evaluate_qualification
from src.domain.lead_facts import clear_pending_question, facts_snapshot, is_answered, questions_asked, record_question, pending_question, record_fact
from src.signals.fact_extractor import extract_facts
from src.signals.extractor import LeadSignalExtractor, LeadSignals


# ---------------------------------------------------------------------------
# Prospect signal mapping
# Converts LeadSignals into the key dict expected by fit_criteria.evaluate_fit.
# Only maps signals that have a corresponding FitSignal.key in fit_criteria.py.
# This is deliberately conservative — unmapped signals return False (safe).
# ---------------------------------------------------------------------------

def _prospect_signals_from_lead(lead: LeadSignals) -> Dict[str, bool]:
    """Map ``LeadSignals`` to the prospect_signals dict used by ``fit_summary``.

    Keys must match ``FitSignal.key`` and ``HardDisqualifier.key`` values
    defined in ``src/clients/sierra/fit_criteria.py``. Add mappings here
    as the extractor gains richer signal detection.

    Current mappings are intentionally conservative — a signal is only set
    True when there is a concrete, unambiguous indicator from the extracted
    fields. Ambiguous signals default to False (safe-by-default for fit_confirmed).
    """
    return {
        # Good fit signals — map from extractor fields
        "high_support_volume": False,           # not yet extractable from text alone
        "repetitive_ticket_types": False,       # requires discovery question answer
        "existing_helpdesk_or_crm": lead.competitor_mention,
        # competitor_mention often surfaces tool names (Zendesk, Salesforce, etc.)
        "wants_autonomous_resolution": lead.buying_signal,
        # buying signal implies they want the product to resolve, not just advise
        "scale_pressure": lead.sentiment in ("negative", "frustration")
                          and lead.urgency == "high",
        "consumer_facing": False,               # not extractable from single message
        "support_team_size_adequate": False,    # requires discovery answer
        "pilot_mindset": lead.intent == "evaluate",
        "budget_signal": lead.objection_type != "price" and lead.buying_signal,

        # Poor fit signals — map from extractor fields
        "very_low_volume": False,               # not extractable from single message
        "purely_complex_cases": False,          # not extractable from single message
        "no_existing_systems": False,           # not extractable from single message
        "enterprise_b2b_only": False,           # not extractable from single message
        "resistant_to_ai_autonomy": lead.objection_type == "capability",
        "budget_concern": lead.objection_type == "price",

        # Hard disqualifiers — map from extractor fields
        "no_api_access": False,                 # not extractable from single message
        "no_knowledge_base": False,             # not extractable from single message
        "crisis_or_sensitive_only": False,      # not extractable from single message
        "regulatory_prohibition": False,        # not extractable from single message
    }


# ---------------------------------------------------------------------------
# Interpretation safety + loop guard
# ---------------------------------------------------------------------------

_log = logging.getLogger(__name__)

# What "we learned nothing" looks like. Used for empty input and total
# interpretation failure; never inferred from a message that actually parsed.
_NO_INFORMATION = LeadSignals(
    intent="general",
    urgency="medium",
    sentiment="neutral",
    objection_type="none",
    human_request=False,
    competitor_mention=False,
    buying_signal=False,
    stakeholder_signal=False,
)

# Trust states whose reply is functionally specific (fit check, thank-you) and
# must not be swapped for generic loop-breaker copy.
_LOOP_GUARD_EXEMPT_STATES = frozenset({TrustState.DECISION_READY, TrustState.COMMITMENT})


def interpret_message(
    extractor: LeadSignalExtractor, raw_message: str
) -> Tuple[LeadSignals, str]:
    """Extract signals without ever letting interpretation failure break a turn.

    Returns ``(signals, status)`` where status is:
    - ``"ok"``       — the configured extractor succeeded.
    - ``"fallback"`` — it raised; the deterministic rule-based extractor was used.
    - ``"empty"``    — blank input; nothing to interpret.
    - ``"failed"``   — everything failed; signals carry no information.

    ``"empty"`` and ``"failed"`` mean *no information*: callers must not advance
    or regress trust on them.
    """
    if not raw_message or not str(raw_message).strip():
        return _NO_INFORMATION, "empty"
    try:
        return extractor.extract(raw_message), "ok"
    except Exception:  # noqa: BLE001 — an interpreter must never take the turn down
        _log.exception("signal extractor failed; falling back to rule-based extraction")
    try:
        return LeadSignalExtractor().extract(raw_message), "fallback"
    except Exception:  # noqa: BLE001
        _log.exception("fallback extractor failed; treating turn as no-information")
        return _NO_INFORMATION, "failed"


def guard_against_repetition(
    metadata: Dict, base_text: str, *, exempt: bool = False
) -> str:
    """Never send the same scripted reply twice in a row.

    Compares the *scripted* text (before substitution) with the previous turn's
    scripted text, so a loop-breaker can't itself become half of an A/B/A loop.
    """
    if exempt:
        metadata[KEY_REPEAT_STREAK] = 0
        metadata[KEY_LAST_BASE_RESPONSE] = base_text
        return base_text
    streak = (
        int(metadata.get(KEY_REPEAT_STREAK, 0)) + 1
        if metadata.get(KEY_LAST_BASE_RESPONSE) == base_text
        else 0
    )
    metadata[KEY_REPEAT_STREAK] = streak
    metadata[KEY_LAST_BASE_RESPONSE] = base_text
    return loop_breaker(streak) if streak > 0 else base_text


# ---------------------------------------------------------------------------
# Orchestration path functions
# ---------------------------------------------------------------------------

def run_mode_transition_path(
    mode_machine: ModeStateMachine,
    *,
    rep_online: bool,
    live_session: bool,
    handoff_triggered: bool,
    awaiting_approval: bool,
    context: Optional[LeadContext] = None,
) -> CollaborationMode:
    """Compute next collaboration mode (autonomous vs rep-assisted variants).

    Passing ``context`` lets the machine record an interruption event when the
    rep drops offline mid-ALERT/RELAY/SHADOW (soul.md value 4).
    """
    return mode_machine.transition(
        rep_online=rep_online,
        live_session=live_session,
        handoff_triggered=handoff_triggered,
        awaiting_approval=awaiting_approval,
        context=context,
    )


def run_customer_trust_path(
    context: LeadContext,
    trust_machine: TrustStateMachine,
    lead_signals: LeadSignals,
) -> TrustState:
    """Update psychological trust from this turn's signals; persist on context."""
    trust_signals = lead_signals_to_trust_signals(lead_signals)
    new_state = trust_machine.transition(trust_signals)
    persist_trust_state(context.metadata, new_state)
    context.customer_state = new_state.value
    return new_state


# STOPGAP — replace when the response contract lands (CLAUDE.md roadmap step 4).
# Customer-safe phrasing of a context / attention trigger, used as the reply
# topic when the prospect raised no objection, so the agent acknowledges what
# was raised instead of repeating its previous template. These are fixed,
# reviewed strings: never build them from message text or trigger labels. Every
# reply they can produce is run through the conformance claims scorer in
# tests/test_trigger_taxonomy_and_trace.py.
NOTICE_TOPIC_PHRASES: Final[Mapping[str, str]] = MappingProxyType({
    HandoffTriggerType.COMPETITOR_MENTION.value: "how this compares with what you use today",
    HandoffTriggerType.STAKEHOLDER_APPROVAL_NEEDED.value: "getting the right people involved",
    HandoffTriggerType.PRICING_DISCUSSION.value: "pricing",
    HandoffTriggerType.STRONG_BUYING_SIGNAL.value: "the next steps",
})


def run_customer_response_path(
    engine: CustomerBehaviorEngine,
    context: LeadContext,
    trust_state: TrustState,
    lead_signals: LeadSignals,
    fit_criteria: Optional[FitCriteria] = None,
    notice_trigger: Optional[str] = None,
    visitor_text: str = "",
) -> str:
    """Generate the next customer-visible message (warm, non-pushy).

    **Fit evaluation (soul.md — conflict hierarchy priority 2):**
    Before generating a response, this function evaluates product fit using
    ``fit_summary()``. The result sets ``fit_confirmed`` in the signal dict
    passed to ``generate_response()``.

    If ``fit_criteria`` is None, fit evaluation is skipped and
    ``fit_confirmed`` defaults to False — the safe path. This maintains
    backward compatibility with tests that don't supply a client criteria
    object and correctly gates the handoff bridge.

    ``fit_confirmed`` is sourced from structured evaluation only — it is
    never inferred from trust state, buying signal, or urgency alone.
    soul.md priority 2: the qualification layer owns this decision.
    """
    topic = ""
    if lead_signals.objection_type != "none":
        topic = lead_signals.objection_type.replace("_", " ")
    elif notice_trigger:
        topic = NOTICE_TOPIC_PHRASES.get(notice_trigger, "")

    # Evaluate product fit against client criteria.
    # soul.md conflict hierarchy priority 2: do not harm the prospect's interest.
    # fit_confirmed=False is the safe default — the fit-check response runs
    # unless the evaluation explicitly clears the threshold.
    fit_confirmed: bool = False
    fit_assessment: Optional[Dict] = None

    if fit_criteria is not None:
        prospect_signals = _prospect_signals_from_lead(lead_signals)
        fit_assessment = fit_summary(prospect_signals, fit_criteria)
        fit_confirmed = fit_assessment["fit_confirmed"]

        # Surface mismatch signal is available for future orchestrator use —
        # e.g. logging, rep notification, or proactive fit-check injection
        # before DECISION_READY is reached. Not yet wired to a specific action.
        if fit_assessment.get("should_surface_mismatch"):
            context.metadata["fit_mismatch_detected"] = True

    if fit_confirmed:
        context.metadata.pop("fit_mismatch_detected", None)

    # Soul v2 CR-1 (iteration 5, step 5): a greeting-only first message gets the opening.
    if int(context.metadata.get(KEY_TURN_COUNT, 0)) <= 1 and is_greeting(visitor_text) and not notice_trigger \
            and not lead_signals.identity_question:
        return OPENING

    # Iteration 4: "that's not what I asked" / "give me a straight answer" are about the conversation: repair it.
    repair_intent = repair.detect(visitor_text)
    if repair_intent and int(context.metadata.get(KEY_TURN_COUNT, 0)) > 1 and not lead_signals.identity_question:
        return repair.reply(context.metadata, repair_intent, int(context.metadata.get(KEY_TURN_COUNT, 0)))

    # Iteration 3 step 2b: answer what the visitor said and ask the one next open question
    # before falling back to the state template. Not used when a notice topic is in play.
    if not notice_trigger and not lead_signals.identity_question and (outcomes.discovery_allowed(context.metadata) or is_why_asked(visitor_text)):
        picked = select_discovery_reply(
            context.metadata, trust_state, int(context.metadata.get(KEY_TURN_COUNT, 0)), visitor_text
        )
        if picked is not None:
            context.metadata["_selector_field"] = picked[1]
            return picked[0]

    return engine.generate_response(
        context,
        {
            "trust_state": trust_state,
            "topic": topic,
            "fit_confirmed": fit_confirmed,
            "identity_question": lead_signals.identity_question,
        },
    )


def run_rep_alert_path(
    rep_engine: RepAssistEngine,
    handoff_manager: HandoffManager,
    context: LeadContext,
    trigger_type: str,
    rep_online: Optional[bool] = None,
    trigger_class: Optional[str] = None,
    also: Optional[List[str]] = None,
) -> AlertBrief:
    """Build internal rep alert brief and enqueue handoff for rep layer pickup.

    Called for every newly-fired trigger of any class, regardless of
    collaboration mode or rep availability: a human requirement must never
    depend on the rep being online.
    """
    brief_trigger = rep_brief_key_for_handoff(trigger_type)
    brief = rep_engine.create_alert_brief(context, brief_trigger)
    handoff_manager.request_rep_handoff(
        context.lead_id,
        {
            "trigger_type": trigger_type,
            "alert_brief": brief.as_dict(),
            "sla_minutes": handoff_manager.get_sla(trigger_type),
            "rep_online_at_trigger": rep_online,
            "trigger_class": trigger_class,
            "also_triggered": list(also or []),
        },
    )
    return brief


# ---------------------------------------------------------------------------
# Result dataclass
# ---------------------------------------------------------------------------

@dataclass
class OrchestrationResult:
    """One turn outcome: what the customer sees and what ops/rep receive."""

    context: LeadContext
    lead_signals: LeadSignals
    trust_state: TrustState
    handoff_triggered: bool
    trigger_type: str
    collaboration_mode: CollaborationMode
    customer_message: Optional[str]
    rep_alert_brief: Optional[AlertBrief]
    fit_confirmed: bool = False
    fit_score: Optional[int] = None
    # --- delivery contract (see collaboration.delivery_policy) --------------
    # ``customer_message`` is ONLY text that is safe to show the customer now:
    # an agent response (AUTONOMOUS) or an approved holding response. Rep-only
    # output lives in ``pending_draft`` / ``rep_suggestion`` and must never be
    # forwarded to the customer channel.
    delivery_status: str = DeliveryStatus.DELIVERED.value
    handoff_queued: bool = False
    human_intervention_open: bool = False
    pending_draft: Optional[str] = None
    pending_draft_id: Optional[str] = None
    rep_suggestion: Optional[str] = None
    interpretation_status: str = "ok"
    # Why this turn ended the way it did (rep-internal; never send to customer).
    decision_trace: Optional[DecisionTrace] = None


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def run_turn(
    *,
    lead_id: str,
    raw_message: str,
    store: MemoryStore,
    signal_extractor: LeadSignalExtractor,
    customer_engine: CustomerBehaviorEngine,
    rep_engine: RepAssistEngine,
    handoff_manager: HandoffManager,
    mode_machine: ModeStateMachine,
    rep_online: bool,
    live_session: bool = False,
    awaiting_approval: bool = False,
    fit_criteria: Optional[FitCriteria] = None,
) -> OrchestrationResult:
    """Execute the full workflow for one inbound customer message.

    Args:
        lead_id: Unique identifier for this lead/conversation.
        raw_message: Raw text from the customer this turn.
        store: Persistent memory store for LeadContext across turns.
        signal_extractor: Extracts structured signals from raw text.
        customer_engine: Generates customer-facing responses.
        rep_engine: Generates rep-facing alert briefs.
        handoff_manager: Evaluates handoff trigger conditions.
        mode_machine: Manages collaboration mode transitions.
        rep_online: Whether the assigned rep is currently available.
        live_session: Whether rep is actively in a live session.
        awaiting_approval: Whether a draft is pending rep approval.
        fit_criteria: Optional client-specific fit criteria for product
            fit evaluation. If None, fit_confirmed defaults to False.
            Pass ``SIERRA_FIT_CRITERIA`` from fit_criteria.py for live use.
    """

    # 1) Load or create lead context from memory store.
    #    Reset the (possibly shared) machine first so one lead's mode can never
    #    bleed into another's; hydrate then restores this lead's persisted mode.
    ctx = store.get(lead_id)
    if ctx is None:
        ctx = LeadContext(lead_id=lead_id)
    mode_machine.current_mode = CollaborationMode.AUTONOMOUS
    hydrate_mode_machine(
        mode_machine, ctx.metadata.get(KEY_COLLABORATION_MODE)
    )
    turn_number = next_turn_number(ctx.metadata)

    # 2) Extract structured signals. Failure degrades (fallback extractor, then
    #    "no information") instead of crashing the turn.
    lead_signals, interpretation_status = interpret_message(signal_extractor, raw_message)
    facts_recorded = _remember_facts(ctx.metadata, raw_message, turn_number)
    qualification = evaluate_qualification(ctx.metadata)
    # Iteration 4: a visitor question is answered from approved text or honestly not answered (knowledge router).
    kb_result = None
    repair_intent = repair.detect(raw_message) if turn_number > 1 else None
    if turn_number > 1 and not lead_signals.identity_question and not is_why_asked(raw_message) and not repair_intent:
        kb_result = knowledge_router.route(raw_message)
    no_information = interpretation_status in ("empty", "failed")
    if not no_information:
        ctx.update_sentiment(lead_signals.sentiment)
    if raw_message and str(raw_message).strip():
        ctx.update_summary(f"User: {raw_message.strip()[:2000]}")

    trust_machine = hydrate_trust_machine(ctx.metadata)

    # 3) Update customer psychological trust state. A turn that taught us
    #    nothing must not move trust in either direction.
    if no_information:
        trust_state = trust_machine.get_state()
        persist_trust_state(ctx.metadata, trust_state)
        ctx.customer_state = trust_state.value
    else:
        trust_state = run_customer_trust_path(ctx, trust_machine, lead_signals)

    # 4) Evaluate triggers (deterministic; the extractor only supplies evidence).
    #    Every trigger has a class (domain.trigger_catalog.TriggerClass):
    #    context / attention notify the rep and let the agent continue;
    #    intervention opens a human moment and holds the conversation.
    handoff_payload = handoff_signal_dict_from_lead(lead_signals, raw_message)
    hits = handoff_manager.evaluate(handoff_payload, ctx)
    handoff_triggered = bool(hits)
    trigger_type = hits[0].trigger_type if hits else HandoffTriggerType.NONE.value
    intervention_hits = [h for h in hits if h.trigger_class == TriggerClass.INTERVENTION.value]
    notice_hits = [h for h in hits if h.trigger_class != TriggerClass.INTERVENTION.value]
    intervention_trigger = intervention_hits[0].trigger_type if intervention_hits else None

    # A human requirement is state, not a one-turn event: an unresolved
    # intervention from an earlier turn still holds the conversation.
    earlier_human_trigger = first_open_human_trigger(ctx.metadata)
    human_hold = intervention_trigger is not None or earlier_human_trigger is not None

    # 5) Transition collaboration mode. Only an intervention puts an online rep
    #    in ALERT; context / attention never take the conversation away.
    collaboration_mode = run_mode_transition_path(
        mode_machine,
        rep_online=rep_online,
        live_session=live_session,
        handoff_triggered=human_hold,
        awaiting_approval=awaiting_approval,
        context=ctx,
    )
    ctx.collaboration_mode = collaboration_mode.value
    persist_collaboration_mode(ctx.metadata, collaboration_mode)
    ctx.rep_online = rep_online

    customer_message: Optional[str] = None
    rep_brief: Optional[AlertBrief] = None
    fit_confirmed: bool = False
    fit_score: Optional[int] = None
    handoff_queued = False
    pending_draft: Optional[str] = None
    pending_draft_id: Optional[str] = None
    rep_suggestion: Optional[str] = None

    # 6) Notify the rep whenever something new fired — online, offline, any
    #    mode. Interventions open (once per trigger until resolved); context /
    #    attention are recorded once per lead. One queue task per turn, keyed
    #    on the highest-precedence newly-notified trigger.
    if handoff_triggered:
        persist_last_trigger(ctx.metadata, trigger_type)
    newly_opened = False
    notified: list = []
    for h in intervention_hits:
        if open_intervention(ctx.metadata, h.trigger_type, human_required=True, turn=turn_number):
            newly_opened = newly_opened or h.trigger_type == intervention_trigger
            notified.append(h)
    if intervention_hits:
        # Anything staged for approval was written before the human moment.
        discard_relay_drafts(ctx.metadata)
    for h in notice_hits:
        if record_rep_notice(
            ctx.metadata, h.trigger_type, trigger_class=h.trigger_class, turn=turn_number
        ):
            notified.append(h)
    if notified:
        lead_hit = notified[0]
        rep_brief = run_rep_alert_path(
            rep_engine,
            handoff_manager,
            ctx,
            lead_hit.trigger_type,
            rep_online=rep_online,
            trigger_class=lead_hit.trigger_class,
            also=[h.trigger_type for h in notified[1:]],
        )
        ctx.add_handoff_event(
            {
                "trigger_type": lead_hit.trigger_type,
                "trigger_class": lead_hit.trigger_class,
                "reason": "handoff_triggered",
                "rep_online": rep_online,
                "turn": turn_number,
            }
        )
        handoff_queued = True

    # 6b) Outcome events (iteration 3 step 3): relay / qualified / disqualified. Only while the
    #     agent is talking on its own; a human hold or a rep in the loop wins.
    outcomes.note_contact_if_given(ctx.metadata)
    outcome_event: Optional[Dict[str, Any]] = None
    if collaboration_mode == CollaborationMode.AUTONOMOUS and not human_hold and interpretation_status not in ("empty", "failed") \
            and not is_why_asked(raw_message) and not repair_intent:  # why-we-ask and repair turns get their reply first
        outcome_event = outcomes.decide_outcome(
            ctx.metadata,
            qualification=qualification,
            buying_signal=bool(lead_signals.buying_signal),
            raw_message=raw_message,
            turn=turn_number,
            exhausted=next_question_field(ctx.metadata) is None,
            human_hold=human_hold,
            kb_miss=(f"{kb_result['id']} / {raw_message[:80]}"
                     if kb_result and _kb_honest_reply_allowed(kb_result, trust_state) else None),
        )
    if outcome_event is not None:
        has_contact = outcomes.has_contact(ctx.metadata)
        outcomes.record_event(ctx.metadata, outcome_event, turn=turn_number, has_contact=has_contact)
        _queue_outcome_handoff(handoff_manager, ctx, outcome_event, qualification, rep_online, turn_number)
        ctx.add_handoff_event({"trigger_type": f"{outcome_event['kind']}:{outcome_event['reason']}",
                               "trigger_class": "outcome", "reason": "outcome_event",
                               "rep_online": rep_online, "turn": turn_number})
        handoff_queued = handoff_queued or outcome_event["kind"] != outcomes.KIND_DISQUALIFIED

    # 7) Authorize delivery, then produce only what the policy allows.
    decision = authorize_delivery(collaboration_mode, human_hold=human_hold)
    loop_guard_applied = False

    if decision.customer_gets_holding_text:
        # soul.md value 4: this moment belongs to a human. Approved static copy
        # only — never unrestricted generation, never silence.
        holding_trigger = intervention_trigger or earlier_human_trigger or trigger_type
        follow_up_index = 0 if newly_opened else int(ctx.metadata.get(KEY_HOLDING_FOLLOW_UPS, 0))
        customer_message = holding_response(
            holding_trigger,
            follow_up=not newly_opened,
            identity_question=lead_signals.identity_question,
            follow_up_index=follow_up_index,
        )
        response_source = "holding:" + holding_copy_id(
            holding_trigger, follow_up=not newly_opened, follow_up_index=follow_up_index
        )
        ctx.metadata[KEY_HOLDING_FOLLOW_UPS] = 0 if newly_opened else follow_up_index + 1
    else:
        ctx.metadata.pop("_selector_field", None)
        base_text = run_customer_response_path(
            customer_engine,
            ctx,
            trust_state,
            lead_signals,
            fit_criteria=fit_criteria,
            notice_trigger=notice_hits[0].trigger_type if notice_hits else None,
            visitor_text=raw_message,
        )
        kb_source: Optional[str] = None
        if kb_result is not None and (kb_result["kind"] == "answer" or _kb_honest_reply_allowed(kb_result, trust_state)):
            base_text = kb_result["text"]  # answered from approved text, or honestly not answered
            kb_source = f"agent:kb:{kb_result['id']}" if kb_result["kind"] == "answer" else f"agent:{kb_result['id']}"
            ctxq = knowledge_router.context_question(kb_result["id"]) if kb_result["kind"] == "answer" else None
            if ctxq and outcome_event is None and not is_answered(ctx.metadata, ctxq[0]) \
                    and not any(q["field"] == ctxq[0] or q["turn"] == turn_number - 1 for q in questions_asked(ctx.metadata)):
                base_text = f"{base_text} {ctxq[1]}"  # CR-2: one context question after the answer; CR-6: not after an ask turn
                record_question(ctx.metadata, ctxq[0], turn=turn_number)
        if outcome_event is not None:
            closed = outcomes.contact_closed(ctx.metadata)  # read before the relay copy records its own ask
            if not outcomes.has_contact(ctx.metadata) and not closed and outcome_event["kind"] == outcomes.KIND_RELAY:
                record_question(ctx.metadata, "contact", turn=turn_number)  # the relay copy asks for contact
            if outcome_event["reason"] == outcomes.R_KB_MISS and kb_result is not None:
                base_text = outcome_copy.kb_miss_copy(kb_result["text"], has_contact=outcomes.has_contact(ctx.metadata),
                                                      contact_closed=closed, topics=outcomes.recap_topics(ctx.metadata))
            else:
                base_text = _outcome_text(outcome_event, outcomes.has_contact(ctx.metadata), closed,
                                          outcomes.recap_topics(ctx.metadata))
                kb_source = None
        agent_text = guard_against_repetition(
            ctx.metadata,
            base_text,
            exempt=(
                lead_signals.identity_question
                or trust_state in _LOOP_GUARD_EXEMPT_STATES
                or outcome_event is not None
                or kb_source is not None
                or bool(repair_intent)
            ),
        )
        loop_guard_applied = agent_text != base_text

        # Expose fit assessment in result for logging and test assertions
        if fit_criteria is not None:
            prospect_signals = _prospect_signals_from_lead(lead_signals)
            assessment = fit_summary(prospect_signals, fit_criteria)
            fit_confirmed = assessment["fit_confirmed"]
            fit_score = assessment["score"]

        if decision.customer_gets_agent_text:
            customer_message = agent_text
            response_source = "agent"
            asked_field = ctx.metadata.get("_selector_field")
            if asked_field and outcome_event is None:
                response_source = "agent:pace" if asked_field == "pace" else "agent:ask:" + str(asked_field)
            if repair_intent and outcome_event is None and not lead_signals.identity_question:
                response_source = f"agent:repair:{repair_intent}"
            if kb_source and not (outcome_event is not None and outcome_event["reason"] != outcomes.R_KB_MISS):
                response_source = kb_source
            if outcome_event is not None:
                response_source = f"agent:outcome:{outcome_event['kind']}:{outcome_event['reason']}"
        elif decision.status == DeliveryStatus.PENDING_APPROVAL:
            # RELAY: the draft goes to the rep, never to the customer.
            pending_draft = agent_text
            pending_draft_id = stage_relay_draft(
                ctx.metadata, agent_text, turn=turn_number
            )
            response_source = "rep_draft"
        else:
            # SHADOW: suggestion for the rep, who owns the conversation.
            rep_suggestion = agent_text
            response_source = "rep_suggestion"

    # 8) Record why, then persist.
    trace = _build_trace(
        turn=turn_number,
        interpretation_status=interpretation_status,
        lead_signals=lead_signals,
        hits=hits,
        intervention_trigger=intervention_trigger,
        newly_opened=newly_opened,
        earlier_human_trigger=earlier_human_trigger,
        notified=notified,
        mode=collaboration_mode,
        mode_reason=mode_machine.last_reason,
        decision=decision,
        response_source=response_source,
        fit_confirmed=fit_confirmed,
        loop_guard_applied=loop_guard_applied,
        facts_recorded=facts_recorded,
        qualification_outcome=qualification["outcome"],
        outcome_event=outcome_event["kind"] if outcome_event else None,
        qualified_handoff=outcomes.has_event(ctx.metadata, outcomes.KIND_QUALIFIED),
        relay_pending=outcomes.relay_open(ctx.metadata),
    )
    append_decision_trace(ctx.metadata, trace.to_dict())
    update_terminal(ctx.metadata, trace.to_dict())
    store.save(ctx)

    return OrchestrationResult(
        context=ctx,
        lead_signals=lead_signals,
        trust_state=trust_state,
        handoff_triggered=handoff_triggered,
        trigger_type=trigger_type,
        collaboration_mode=collaboration_mode,
        customer_message=customer_message,
        rep_alert_brief=rep_brief,
        fit_confirmed=fit_confirmed,
        fit_score=fit_score,
        delivery_status=decision.status.value,
        handoff_queued=handoff_queued,
        human_intervention_open=has_open_human_intervention(ctx.metadata),
        pending_draft=pending_draft,
        pending_draft_id=pending_draft_id,
        rep_suggestion=rep_suggestion,
        interpretation_status=interpretation_status,
        decision_trace=trace,
    )


def _kb_honest_reply_allowed(kb_result: Dict[str, str], trust_state: TrustState) -> bool:
    """An honest "no verified answer" (and its relay) for a question about a known unknown (pricing, security, setup,
    contracts...) is right in every state: an empathy template in its place ignores the question. A question no entry
    matches (a plain miss) keeps the empathy-first states as they are."""
    return kb_result["kind"] == "unverified" or (kb_result["kind"] == "miss" and trust_state in SELECTOR_STATES)


def apply_session_event(ctx: LeadContext, event: str, *, handoff_manager: HandoffManager) -> Dict[str, Any]:
    """Leave signals (step 4). idle: relay once for an engaged visitor with no human hold, with the
    message staged in the outbox. close: tell the rep once, never message the visitor. Neither
    changes trust state, and both are no-ops for a session that never got past the greeting."""
    turn = int(ctx.metadata.get(KEY_TURN_COUNT, 0))
    human_hold = has_open_human_intervention(ctx.metadata)
    rep_online = bool(ctx.rep_online)
    task: Optional[str] = None
    if event == outcomes.EVENT_IDLE:
        autonomous = str(ctx.collaboration_mode or "autonomous").lower().endswith("autonomous")
        ev = outcomes.decide_idle(ctx.metadata, human_hold=human_hold or not autonomous, turn=turn)
        if ev is not None:
            has_contact = outcomes.has_contact(ctx.metadata)
            qualification = evaluate_qualification(ctx.metadata)
            outcomes.record_event(ctx.metadata, ev, turn=turn, has_contact=has_contact)
            _queue_outcome_handoff(handoff_manager, ctx, ev, qualification, rep_online, turn)
            ctx.add_handoff_event({"trigger_type": "relay:leave_intent", "trigger_class": "outcome",
                                   "reason": "outcome_event", "rep_online": rep_online, "turn": turn})
            ctx.metadata.setdefault(KEY_OUTBOX, []).append(
                {"draft_id": f"event-idle-{turn}", "message": outcome_copy.idle_copy(
                    has_contact=has_contact, contact_closed=outcomes.contact_closed(ctx.metadata))})
            task = "relay:leave_intent"
    elif event == outcomes.EVENT_CLOSE and turn >= 2 and not outcomes.close_already_told(ctx.metadata):
        handoff_manager.request_rep_handoff(ctx.lead_id, {
            "trigger_type": outcomes.TASK_SESSION_CLOSED, "handoff_type": "close_notice",
            "evidence": "visitor closed the chat", "facts": facts_snapshot(ctx.metadata),
            "qualification": evaluate_qualification(ctx.metadata),
            "outcome_events": outcomes.event_kinds(ctx.metadata), "human_hold": human_hold,
            "sla_minutes": 60, "rep_online_at_trigger": rep_online, "turn": turn})
        task = outcomes.TASK_SESSION_CLOSED
    outcomes.record_session_event(ctx.metadata, event, turn=turn, task=task)
    record_exit(ctx.metadata, event=event, turn=turn, shared_contact=outcomes.has_contact(ctx.metadata))
    return {"recorded": True, "task": task}


def _outcome_text(event: Dict[str, Any], has_contact: bool, contact_closed: bool = False,
                  topics: tuple = ()) -> str:
    if event["kind"] == outcomes.KIND_RELAY:
        return outcome_copy.relay_copy(event["reason"], has_contact=has_contact, contact_closed=contact_closed,
                                       topics=topics)
    if event["kind"] == outcomes.KIND_QUALIFIED:
        return outcome_copy.QUALIFIED_COPY
    return outcome_copy.DISQUALIFIED_COPY


def _queue_outcome_handoff(
    handoff_manager: HandoffManager, ctx: LeadContext, event: Dict[str, Any],
    qualification: Dict[str, Any], rep_online: bool, turn: int,
) -> None:
    """Tell the rep, with evidence. Disqualified is an outcome, not a handoff: nothing is queued."""
    if event["kind"] == outcomes.KIND_DISQUALIFIED:
        return
    is_relay = event["kind"] == outcomes.KIND_RELAY
    handoff_manager.request_rep_handoff(
        ctx.lead_id,
        {
            "trigger_type": f"{event['kind']}:{event['reason']}",
            "handoff_type": event["kind"],
            "evidence": event["evidence"],
            "qualification": {"outcome": qualification["outcome"], "met": qualification["met"],
                              "unmet": qualification["unmet"]},
            "facts": facts_snapshot(ctx.metadata),
            "sla_minutes": outcomes.RELAY_WINDOW_SECONDS // 60 if is_relay else 60,
            "rep_online_at_trigger": rep_online,
            "turn": turn,
        },
    )


def _remember_facts(metadata: dict, raw_message: str, turn: int) -> List[str]:
    """Record what the visitor stated (iteration 3, step 1). Memory only: never decides anything,
    and an extraction error must not take the turn down."""
    try:
        pending = pending_question(metadata)
        recorded: List[str] = []
        for f in extract_facts(raw_message, pending_field=pending):
            outcome = record_fact(metadata, f.field, f.value, turn=turn, evidence=f.evidence, status=f.status)
            if outcome in ("new", "updated", "conflict"):
                recorded.append(f.field)
        if pending and any(f == pending for f in recorded):
            clear_pending_question(metadata)
        return recorded
    except Exception:  # noqa: BLE001
        _log.exception("fact extraction failed; continuing without memory for this turn")
        return []


def _build_trace(
    *,
    turn: int,
    interpretation_status: str,
    lead_signals: LeadSignals,
    hits: List[TriggerHit],
    intervention_trigger: Optional[str],
    newly_opened: bool,
    earlier_human_trigger: Optional[str],
    notified: List[TriggerHit],
    mode: CollaborationMode,
    mode_reason: str,
    decision,
    response_source: str,
    fit_confirmed: bool,
    loop_guard_applied: bool,
    facts_recorded: Optional[List[str]] = None,
    qualification_outcome: Optional[str] = None,
    outcome_event: Optional[str] = None,
    qualified_handoff: bool = False,
    relay_pending: bool = False,
) -> DecisionTrace:
    if intervention_trigger and newly_opened:
        action, which = INTERVENTION_OPENED, intervention_trigger
    elif intervention_trigger:
        action, which = INTERVENTION_ALREADY_OPEN, intervention_trigger
    elif earlier_human_trigger:
        action, which = INTERVENTION_CARRIED_OVER, earlier_human_trigger
    else:
        action, which = INTERVENTION_NONE, None

    if notified:
        lead = notified[0]
        why = f"queued {lead.trigger_type} [{lead.trigger_class}]"
        if len(notified) > 1:
            why += "; also " + ", ".join(h.trigger_type for h in notified[1:])
    elif hits:
        why = "already notified / open: " + ", ".join(h.trigger_type for h in hits)
    else:
        why = "no trigger fired"

    return DecisionTrace(
        turn=turn,
        interpretation_status=interpretation_status,
        signals=lead_signals.as_dict(),
        triggers=list(hits),
        primary_trigger=hits[0].trigger_type if hits else HandoffTriggerType.NONE.value,
        primary_class=hits[0].trigger_class if hits else None,
        intervention_action=action,
        intervention_trigger=which,
        handoff_type=handoff_type_for(action, qualified=qualified_handoff, relay_pending=relay_pending),
        rep_notified=bool(notified),
        rep_notified_reason=why,
        mode=mode.value,
        mode_reason=mode_reason,
        delivery_status=decision.status.value,
        delivery_reason=decision.reason,
        response_source=response_source,
        outcome=outcome_for_delivery_status(decision.status.value),
        fit_confirmed=fit_confirmed,
        loop_guard_applied=loop_guard_applied,
        facts_recorded=list(facts_recorded or []),
        qualification_outcome=qualification_outcome,
        outcome_event=outcome_event,
    )


# ---------------------------------------------------------------------------
# Dependency wiring
# ---------------------------------------------------------------------------

def build_default_dependencies() -> tuple[
    MemoryStore,
    LeadSignalExtractor,
    CustomerBehaviorEngine,
    RepAssistEngine,
    HandoffManager,
    ModeStateMachine,
    HandoffQueue,
]:
    """Wire default in-memory dependencies for CLI or tests.

    Does not include fit_criteria — pass ``SIERRA_FIT_CRITERIA`` explicitly
    to ``run_turn()`` for live use. Tests that don't need fit evaluation
    can omit it; fit_confirmed will default to False (safe path).
    """
    store = MemoryStore()
    queue = HandoffQueue()
    return (
        store,
        LeadSignalExtractor(),
        CustomerBehaviorEngine(),
        RepAssistEngine(),
        HandoffManager(queue),
        ModeStateMachine(),
        queue,
    )
