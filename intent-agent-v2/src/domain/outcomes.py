"""Outcome events: relay, qualified, disqualified (iteration 3, step 3).

Owner decisions (``evals/PLAN_BEHAVIOR_LAYER.md`` 6.1):
- ``relay`` is a handoff type, not the old approval mode. The agent says a person will
  follow up, invites contact, tells the rep with evidence, and keeps conversing.
  Triggers: a knowledge-base miss (iteration 4), unsure whether the lead qualifies (after every askable question is closed),
  "ready to sign" while qualification signals are missing, leave intent. KB miss is iteration 4.
- An explicit human request or any open intervention always wins (``alert``): no outcome
  event is decided while a human hold is open.
- ``qualified`` hands the lead to the team; ``disqualified`` is an outcome, not a handoff.
- The 24-hour promise (amends R32) is for relay copy only. It starts once the visitor has left
  contact; a missed 24 hours must be visible to the rep (``overdue``).

Each kind fires once per session. Pure state + decisions here; the orchestrator does I/O.
"""

from __future__ import annotations

import re
import time
from typing import Any, Dict, List, Optional

from src.domain.lead_facts import KEY_FACTS, STATUS_DECLINED, questions_asked, stated_value
from src.domain.qualification import DISQUALIFIED, QUALIFIED, UNCERTAIN

KEY_OUTCOMES = "outcome_events"

KIND_RELAY, KIND_QUALIFIED, KIND_DISQUALIFIED = "relay", "qualified", "disqualified"
R_UNSURE = "unsure_after_questions"
R_READY = "ready_to_sign_signals_missing"
R_LEAVE = "leave_intent"
R_KB_MISS = "kb_miss"
R_SEND = "send_request"          # soul v2 CR-5: the visitor asks for something to be sent
R_FIT_CLEAR = "fit_clear_needs_person"  # soul v2 CR-5: every other criterion is met, only a way to reach them is missing
R_QUALIFIED = "criteria_met"
R_DQ = "clear_disqualifier"

RELAY_WINDOW_SECONDS = 24 * 60 * 60


def now() -> float:
    return time.time()


# Leave cues. Deliberately narrow: "go through procurement" and "go live" must not match.
_LEAVE = re.compile(
    r"\b(?:i|we)\s+(?:have|need|gotta|got)\s+to\s+(?:go|leave|run|drop off|head out)\b(?!\s+(?:through|live|with|over|back to))|"
    r"\b(?:i'?m|i am|we'?re)\s+(?:leaving|heading out|going now)\b|\bgotta (?:go|run)\b|"
    r"\bi'?ll\s+(?:come|be)\s+back\s+(?:later|another time|some other time)\b|"
    r"\b(?:send|email|message)\s+me\s+(?:something|the info|more info|details)\s+(?:later|afterwards)\b|"
    r"\b(?:follow up|get back to) (?:with )?me\s+(?:later|tomorrow|next week)\b|"
    r"\b(?:talk|speak|chat)\s+(?:to you )?(?:later|another time)\b", re.I)


# The visitor asks for something to be sent (soul v2 CR-5). Narrow on purpose; "send me ... later" is a leave cue.
_SEND = re.compile(
    r"\b(?:can|could|would|will)\s+you\s+(?:please\s+)?(?:send|email|mail|forward)\s+(?:me|us|it|that|this)\b|"
    r"\b(?:please\s+)?(?:send|email|mail)\s+(?:me|us)\s+(?:the|a|an|some|more|that|your|any)\b", re.I)


def detect_send_request(text: str) -> Optional[str]:
    m = _SEND.search(text or "")
    return m.group(0) if m else None


# Topics the rep will receive, in a fixed order (the recap names topics, never values, so it can be enumerated).
RECAP_TOPICS = (
    (("crm",), "your CRM"),
    (("inquiry_volume_band", "company_size"), "your inquiry volume"),
    (("timeline",), "your timeline"),
    (("budget",), "your budget"),
    (("who_decides",), "who decides"),
    (("decision_process",), "your decision process"),
    (("region_group",), "your region"),
)


def recap_topics(metadata: Dict[str, Any]) -> tuple:
    """Topics the visitor has stated, i.e. exactly what the rep's facts snapshot will hold (soul v2 CR-5 recap)."""
    return tuple(label for fields, label in RECAP_TOPICS if any(stated_value(metadata, f) is not None for f in fields))


def detect_leave_intent(text: str) -> Optional[str]:
    m = _LEAVE.search(text or "")
    return m.group(0) if m else None


def _state(metadata: Dict[str, Any]) -> Dict[str, Any]:
    return metadata.setdefault(KEY_OUTCOMES, {"events": [], "relay": None})


def snapshot(metadata: Dict[str, Any]) -> Dict[str, Any]:
    s = metadata.get(KEY_OUTCOMES, {"events": [], "relay": None})
    return {"events": [dict(e) for e in s["events"]], "relay": dict(s["relay"]) if s.get("relay") else None}


def discovery_allowed(metadata: Dict[str, Any]) -> bool:
    """While a relay is open the agent stops discovery questions, except after a knowledge miss: one unanswered
    question is no reason to stop getting to know the visitor (iteration 4)."""
    r = metadata.get(KEY_OUTCOMES, {}).get("relay")
    return not relay_open(metadata) or bool(r and r.get("reason") == R_KB_MISS)


def has_event(metadata: Dict[str, Any], kind: str) -> bool:
    return any(e["kind"] == kind for e in metadata.get(KEY_OUTCOMES, {}).get("events", []))


def relay_open(metadata: Dict[str, Any]) -> bool:
    r = metadata.get(KEY_OUTCOMES, {}).get("relay")
    return bool(r) and not r.get("followed_up_at")


def decide_outcome(
    metadata: Dict[str, Any],
    *,
    qualification: Dict[str, Any],
    buying_signal: bool,
    raw_message: str,
    turn: int,
    exhausted: bool,
    human_hold: bool,
    kb_miss: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    """Return {kind, reason, evidence} for an event that should fire this turn, else None."""
    if human_hold:
        return None
    outcome = qualification["outcome"]
    if outcome == DISQUALIFIED:
        if not has_event(metadata, KIND_DISQUALIFIED):
            d = qualification["disqualifiers"][0]
            return {"kind": KIND_DISQUALIFIED, "reason": R_DQ, "evidence": f"{d['id']}: {d.get('evidence')}"}
        return None
    if outcome == QUALIFIED:
        if not has_event(metadata, KIND_QUALIFIED):
            return {"kind": KIND_QUALIFIED, "reason": R_QUALIFIED, "evidence": "all required criteria met"}
        return None
    if has_event(metadata, KIND_RELAY) or has_event(metadata, KIND_DISQUALIFIED):
        return None
    leave = detect_leave_intent(raw_message)
    if leave:
        return {"kind": KIND_RELAY, "reason": R_LEAVE, "evidence": leave}
    if buying_signal and outcome != QUALIFIED:
        return {"kind": KIND_RELAY, "reason": R_READY, "evidence": "buying signal while criteria unmet: "
                + ", ".join(qualification["unmet"][:4])}
    # A request to send something (CR-5). A specific unverified entry (security, pricing) keeps its own honest miss
    # copy, which says what is not known; only the generic miss yields to the send request.
    send = detect_send_request(raw_message)
    if send and (not kb_miss or kb_miss.startswith("kb_miss /")):
        return {"kind": KIND_RELAY, "reason": R_SEND, "evidence": send}
    # The visitor asked something the knowledge base cannot answer (owner: a KB miss triggers relay).
    if kb_miss:
        return {"kind": KIND_RELAY, "reason": R_KB_MISS, "evidence": f"no verified answer: {kb_miss}"}
    # Only contact missing is not "unsure": the next step is to ask for it (step 4), not to relay.
    unmet_other = [u for u in qualification["unmet"] if u != "Q-1 contact"]
    if outcome == UNCERTAIN and exhausted and turn > 1 and unmet_other:
        return {"kind": KIND_RELAY, "reason": R_UNSURE, "evidence": "unmet: " + ", ".join(qualification["unmet"])}
    # Soul v2 CR-5: everything else is met and only a way to reach them is missing. The agent cannot take it further
    # itself, so it offers a person, once, unless the contact question was declined or already asked.
    if outcome == UNCERTAIN and exhausted and turn > 1 and not unmet_other and not contact_closed(metadata) \
            and not has_contact(metadata):
        return {"kind": KIND_RELAY, "reason": R_FIT_CLEAR, "evidence": "all criteria met except a way to reach them"}
    return None


def record_event(metadata: Dict[str, Any], event: Dict[str, Any], *, turn: int, has_contact: bool) -> None:
    s = _state(metadata)
    s["events"].append({"kind": event["kind"], "reason": event["reason"], "turn": turn,
                        "evidence": event["evidence"], "at": now()})
    if event["kind"] == KIND_RELAY:
        t = now()
        s["relay"] = {"opened_turn": turn, "opened_at": t, "reason": event["reason"],
                      "contact_at": t if has_contact else None,
                      "due_at": t + RELAY_WINDOW_SECONDS if has_contact else None,
                      "followed_up_at": None}


def note_contact(metadata: Dict[str, Any]) -> None:
    """Call every turn after memory: starts the 24-hour clock once contact exists."""
    r = metadata.get(KEY_OUTCOMES, {}).get("relay")
    if r and r.get("contact_at") is None:
        t = now()
        r["contact_at"] = t
        r["due_at"] = t + RELAY_WINDOW_SECONDS


def mark_followed_up(metadata: Dict[str, Any]) -> bool:
    r = metadata.get(KEY_OUTCOMES, {}).get("relay")
    if not r or r.get("followed_up_at"):
        return False
    r["followed_up_at"] = now()
    return True


def overdue(metadata: Dict[str, Any], at: Optional[float] = None) -> Optional[Dict[str, Any]]:
    """The relay record if its 24 hours passed with no follow-up, else None."""
    r = metadata.get(KEY_OUTCOMES, {}).get("relay")
    t = now() if at is None else at
    if r and r.get("due_at") and not r.get("followed_up_at") and t > r["due_at"]:
        return {**r, "overdue_by_seconds": int(t - r["due_at"])}
    return None


def event_kinds(metadata: Dict[str, Any]) -> List[str]:
    return [e["kind"] for e in metadata.get(KEY_OUTCOMES, {}).get("events", [])]


def has_contact(metadata: Dict[str, Any]) -> bool:
    return bool(stated_value(metadata, "contact_email") or stated_value(metadata, "contact_phone"))


def contact_closed(metadata: Dict[str, Any]) -> bool:
    """Soul v2 value 3 / CR-4: the contact question is closed (declined, or already asked and not answered).

    A closed question is never asked again, in any copy. Contact stated means it is answered, not closed."""
    if has_contact(metadata):
        return False
    facts = metadata.get(KEY_FACTS, {})
    if any(facts.get(k, {}).get("status") == STATUS_DECLINED for k in ("contact_email", "contact_phone")):
        return True
    return "contact" in {q["field"] for q in questions_asked(metadata)}


def note_contact_if_given(metadata: Dict[str, Any]) -> None:
    if has_contact(metadata):
        note_contact(metadata)


# --- Leave signals from the browser (iteration 3 step 4) -----------------------------------------
KEY_SESSION_EVENTS = "session_events"
EVENT_IDLE, EVENT_CLOSE = "idle", "close"
TASK_SESSION_CLOSED = "session_closed"


def decide_idle(metadata: Dict[str, Any], *, human_hold: bool, turn: int) -> Optional[Dict[str, Any]]:
    """An idle timeout is a leave signal: relay once, only for an engaged visitor and no human hold.

    Not after a qualified/disqualified/relay event (already decided or already told), and not
    on a greeting-only session (turn < 2: nothing to follow up on)."""
    if human_hold or turn < 2:
        return None
    if any(has_event(metadata, k) for k in (KIND_RELAY, KIND_QUALIFIED, KIND_DISQUALIFIED)):
        return None
    return {"kind": KIND_RELAY, "reason": R_LEAVE, "evidence": "idle timeout"}


def record_session_event(metadata: Dict[str, Any], event: str, *, turn: int, task: Optional[str]) -> None:
    metadata.setdefault(KEY_SESSION_EVENTS, []).append({"event": event, "turn": turn, "at": now(), "task": task})


def close_already_told(metadata: Dict[str, Any]) -> bool:
    return any(e["task"] == TASK_SESSION_CLOSED for e in metadata.get(KEY_SESSION_EVENTS, []))
