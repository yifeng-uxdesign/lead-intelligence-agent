"""Well-known keys and helpers for persisted session state (avoids metadata typos).

Internal state (trust, mode) is stored on ``LeadContext.metadata`` for serialization
simplicity; helpers keep customer vs system boundaries explicit.
"""

from __future__ import annotations

import uuid
from typing import Any, Dict, Final, List, Optional

from src.collaboration.mode_state_machine import CollaborationMode, ModeStateMachine
from src.customer_layer.trust_state_machine import TrustState, TrustStateMachine

KEY_PSYCHOLOGICAL_TRUST: Final[str] = "psychological_trust_state"
KEY_COLLABORATION_MODE: Final[str] = "collaboration_mode"
# Reserved for rep-only CRM notes — must never be copied into customer responses.
KEY_REP_INTERNAL_NOTES: Final[str] = "rep_internal_notes"

# --- Backend-owned authorization state (never accepted from the browser) -----
KEY_TURN_COUNT: Final[str] = "turn_count"
KEY_LAST_TRIGGER: Final[str] = "last_trigger_type"
KEY_LIVE_SESSION: Final[str] = "live_session"
KEY_APPROVAL_REQUIRED: Final[str] = "approval_required"
KEY_PENDING_INTERVENTIONS: Final[str] = "pending_interventions"
KEY_PENDING_DRAFTS: Final[str] = "pending_relay_drafts"
KEY_OUTBOX: Final[str] = "customer_outbox"
# Anti-loop memory: the last *scripted* agent response (before any loop-breaker
# substitution) and how many times in a row it would have repeated.
KEY_LAST_BASE_RESPONSE: Final[str] = "last_base_response"
KEY_REPEAT_STREAK: Final[str] = "repeat_streak"
KEY_TERMINAL: Final[str] = "terminal"
# Follow-up holding replies sent since the current intervention opened (picks the variant).
KEY_HOLDING_FOLLOW_UPS: Final[str] = "holding_follow_ups"
# Context / attention triggers the rep has already been told about (dedup).
KEY_REP_NOTICES: Final[str] = "rep_notices"
# Rep-internal per-turn decision traces (newest last, capped).
KEY_DECISION_TRACE: Final[str] = "decision_trace"
DECISION_TRACE_KEEP: Final[int] = 50


def hydrate_trust_machine(context_metadata: dict[str, Any]) -> TrustStateMachine:
    """Restore trust FSM from prior turn."""
    machine = TrustStateMachine()
    raw = context_metadata.get(KEY_PSYCHOLOGICAL_TRUST)
    if isinstance(raw, str) and raw:
        try:
            machine.current_state = TrustState[raw]
        except KeyError:
            pass
    return machine


def persist_trust_state(metadata: dict[str, Any], state: TrustState) -> None:
    metadata[KEY_PSYCHOLOGICAL_TRUST] = state.name


def hydrate_mode_machine(machine: ModeStateMachine, stored: Optional[str]) -> None:
    """Restore collaboration mode from persisted context."""
    if not stored:
        return
    try:
        machine.current_mode = CollaborationMode(stored)
    except ValueError:
        pass


def persist_collaboration_mode(metadata: dict[str, Any], mode: CollaborationMode) -> None:
    metadata[KEY_COLLABORATION_MODE] = mode.value


# ---------------------------------------------------------------------------
# Turn counter / last trigger
# ---------------------------------------------------------------------------

def next_turn_number(metadata: dict[str, Any]) -> int:
    """Increment and return the 1-based turn counter."""
    n = int(metadata.get(KEY_TURN_COUNT, 0)) + 1
    metadata[KEY_TURN_COUNT] = n
    return n


def persist_last_trigger(metadata: dict[str, Any], trigger_type: str) -> None:
    metadata[KEY_LAST_TRIGGER] = trigger_type


# ---------------------------------------------------------------------------
# Pending human interventions
#
# An intervention is a handoff the rep has not resolved yet. It lives in
# metadata, NOT in the collaboration mode, so that a mode change (for example
# the rep going offline, which resets the mode to AUTONOMOUS) can never erase
# the fact that a human is required.
# ---------------------------------------------------------------------------

def open_intervention(
    metadata: dict[str, Any],
    trigger_type: str,
    *,
    human_required: bool,
    turn: int,
) -> bool:
    """Record an unresolved handoff. Returns False if this trigger is already open."""
    items: List[Dict[str, Any]] = metadata.setdefault(KEY_PENDING_INTERVENTIONS, [])
    if any(i.get("trigger_type") == trigger_type for i in items):
        return False
    items.append(
        {
            "trigger_type": trigger_type,
            "human_required": bool(human_required),
            "opened_turn": turn,
        }
    )
    return True


def open_interventions(metadata: dict[str, Any]) -> List[Dict[str, Any]]:
    return [dict(i) for i in metadata.get(KEY_PENDING_INTERVENTIONS, [])]


def first_open_human_trigger(metadata: dict[str, Any]) -> Optional[str]:
    """Oldest unresolved trigger that requires a human, if any."""
    for item in metadata.get(KEY_PENDING_INTERVENTIONS, []):
        if item.get("human_required"):
            return str(item.get("trigger_type"))
    return None


def has_open_human_intervention(metadata: dict[str, Any]) -> bool:
    return first_open_human_trigger(metadata) is not None


def resolve_interventions(metadata: dict[str, Any]) -> int:
    """Rep action: clear all pending interventions. Returns how many were cleared."""
    n = len(metadata.get(KEY_PENDING_INTERVENTIONS, []))
    metadata[KEY_PENDING_INTERVENTIONS] = []
    return n


# ---------------------------------------------------------------------------
# Rep notices (context / attention triggers)
#
# These inform the rep without opening an intervention. Each trigger type is
# sent once per lead so a prospect who keeps mentioning a competitor does not
# re-page the rep every turn.
# ---------------------------------------------------------------------------

def record_rep_notice(
    metadata: dict[str, Any], trigger_type: str, *, trigger_class: str, turn: int
) -> bool:
    """Record that the rep was told about this trigger. False if already told."""
    items: List[Dict[str, Any]] = metadata.setdefault(KEY_REP_NOTICES, [])
    if any(i.get("trigger_type") == trigger_type for i in items):
        return False
    items.append({"trigger_type": trigger_type, "trigger_class": trigger_class, "turn": turn})
    return True


def rep_notices(metadata: dict[str, Any]) -> List[Dict[str, Any]]:
    return [dict(i) for i in metadata.get(KEY_REP_NOTICES, [])]


# ---------------------------------------------------------------------------
# Decision trace (rep-internal)
# ---------------------------------------------------------------------------

def append_decision_trace(metadata: dict[str, Any], trace: Dict[str, Any]) -> None:
    items: List[Dict[str, Any]] = metadata.setdefault(KEY_DECISION_TRACE, [])
    items.append(trace)
    del items[:-DECISION_TRACE_KEEP]


def decision_traces(metadata: dict[str, Any]) -> List[Dict[str, Any]]:
    return [dict(t) for t in metadata.get(KEY_DECISION_TRACE, [])]


# ---------------------------------------------------------------------------
# RELAY drafts and the customer outbox
#
# Drafts are rep-only. A draft reaches the customer outbox only through
# ``release_relay_draft``, which the API exposes solely behind rep auth.
# ---------------------------------------------------------------------------

def stage_relay_draft(metadata: dict[str, Any], text: str, *, turn: int) -> str:
    """Store a draft awaiting approval. A newer draft supersedes any older one."""
    draft_id = f"draft-{uuid.uuid4().hex[:12]}"
    metadata[KEY_PENDING_DRAFTS] = [
        {"draft_id": draft_id, "text": text, "created_turn": turn}
    ]
    return draft_id


def pending_relay_drafts(metadata: dict[str, Any]) -> List[Dict[str, Any]]:
    return [dict(d) for d in metadata.get(KEY_PENDING_DRAFTS, [])]


def discard_relay_drafts(metadata: dict[str, Any]) -> int:
    n = len(metadata.get(KEY_PENDING_DRAFTS, []))
    metadata[KEY_PENDING_DRAFTS] = []
    return n


def release_relay_draft(
    metadata: dict[str, Any],
    draft_id: str,
    *,
    edited_text: Optional[str] = None,
) -> Optional[str]:
    """Approve a pending draft: move it to the outbox and return the released text.

    Returns None when ``draft_id`` is not currently pending (unknown, already
    released, rejected, or superseded). A non-empty ``edited_text`` is the
    rep's own wording and replaces the agent draft.
    """
    drafts = metadata.get(KEY_PENDING_DRAFTS, [])
    match = next((d for d in drafts if d.get("draft_id") == draft_id), None)
    if match is None:
        return None
    text = (edited_text or "").strip() or str(match["text"])
    metadata[KEY_PENDING_DRAFTS] = [d for d in drafts if d is not match]
    metadata.setdefault(KEY_OUTBOX, []).append({"draft_id": draft_id, "message": text})
    return text


def reject_relay_draft(metadata: dict[str, Any], draft_id: str) -> bool:
    drafts = metadata.get(KEY_PENDING_DRAFTS, [])
    kept = [d for d in drafts if d.get("draft_id") != draft_id]
    metadata[KEY_PENDING_DRAFTS] = kept
    return len(kept) != len(drafts)


def drain_outbox(metadata: dict[str, Any]) -> List[Dict[str, Any]]:
    """Return and clear rep-approved messages waiting for the customer."""
    items = list(metadata.get(KEY_OUTBOX, []))
    metadata[KEY_OUTBOX] = []
    return items


# ---------------------------------------------------------------------------
# Session terminal record (iteration 2; schema: evals/drafts/TRACE_SCHEMA.md)
#
# What the code can know today: whether a person was needed (an intervention
# opened) and how many replies were loop-breaker substitutions. It cannot yet
# know ``qualified_handed_to_rep``, ``disqualified`` or ``informational_only``
# (no qualification state, no session close), so those are never emitted.
# ---------------------------------------------------------------------------

TERMINAL_NONE = "none"                              # no terminal outcome reached (yet)
TERMINAL_HUMAN_HANDOFF = "human_handoff_on_trigger"
TERMINAL_QUALIFIED = "qualified_handed_to_rep"
TERMINAL_DISQUALIFIED = "disqualified"
# Soul v2 value 10 / will-not-do (iteration 5, step 4): the visitor engaged, then left (idle or close) and shared no contact.
# It is a legitimate outcome, never a failure: ``counts_as_failure`` is always False so no metric can read it as one.
TERMINAL_LEFT_WITHOUT_SHARING = "left_without_sharing"


def update_terminal(metadata: dict[str, Any], trace: Dict[str, Any]) -> Dict[str, Any]:
    t = metadata.setdefault(
        KEY_TERMINAL,
        {"outcome": TERMINAL_NONE, "reached_at_turn": None, "trigger": None,
         "fallback_count": 0, "turns": 0},
    )
    t["turns"] = max(int(t.get("turns", 0)), int(trace["turn"]))
    if trace.get("loop_guard_applied"):
        t["fallback_count"] = int(t.get("fallback_count", 0)) + 1
    if t["outcome"] == TERMINAL_NONE and trace.get("intervention_action") == "opened":
        t.update(outcome=TERMINAL_HUMAN_HANDOFF, reached_at_turn=trace["turn"],
                 trigger=trace.get("intervention_trigger"))
    if t["outcome"] == TERMINAL_NONE and trace.get("outcome_event") in ("qualified", "disqualified"):
        t.update(outcome=TERMINAL_QUALIFIED if trace["outcome_event"] == "qualified" else TERMINAL_DISQUALIFIED,
                 reached_at_turn=trace["turn"], trigger=trace["outcome_event"])
    return t


def terminal_record(metadata: dict[str, Any]) -> Dict[str, Any]:
    return dict(metadata.get(KEY_TERMINAL, {}))


def record_exit(metadata: dict[str, Any], *, event: str, turn: int, shared_contact: bool) -> Dict[str, Any]:
    """Record how an engaged session ended (idle or close). First exit wins.

    Anonymous and aggregate by design: it stores counts and the event, no text. ``answered_turns`` is the number of
    replies that came from an approved knowledge answer, so "left after being answered" can be told from "left with
    nothing"; it is data, not a judgement of quality."""
    t = metadata.setdefault(
        KEY_TERMINAL,
        {"outcome": TERMINAL_NONE, "reached_at_turn": None, "trigger": None, "fallback_count": 0, "turns": 0},
    )
    if turn < 2 or "exit" in t:
        return t
    answered = sum(1 for tr in decision_traces(metadata) if str(tr.get("response_source", "")).startswith("agent:kb:"))
    t["exit"] = {"event": event, "turn": turn, "shared_contact": bool(shared_contact), "answered_turns": answered,
                 "counts_as_failure": False}
    if t["outcome"] == TERMINAL_NONE and not shared_contact:
        t.update(outcome=TERMINAL_LEFT_WITHOUT_SHARING, reached_at_turn=turn, trigger=event)
    return t
