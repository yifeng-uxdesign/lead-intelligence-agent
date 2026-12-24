"""Discovery reply selector (iteration 3, step 2b).

Why it exists: the state templates answered the *state*, not the visitor, and the loop
guard's menu filled the gaps (baseline: 12 of 24 replies in the held-out conversations
were that menu). This module answers what the visitor just said, then asks the one next
question nobody has answered, and only then falls back to the old templates.

Rules (owner R4 to R6, R39, R41; soul.md values 3 and 5):
- never ask a field that is stated, declined or unknown (R4, R39), nor one already asked;
- one question per reply, always skippable ("not sure" is a fine answer, R6);
- the acknowledgement may repeat only what the visitor said (their CRM name, their own
  number) and makes no claim of its own;
- contact is asked last, once, with consent wording (R41, step 4): only after every other askable
  field is closed, never if it is stated, declined or already asked, and it is optional;
- not used when the visitor just asked something (guard, iteration 4): it must not skip their question;
- not used while the visitor is hesitating or objecting (those states need empathy first),
  at the decision moment, or on turn 1 (a greeting).

Soul v2 clauses this module serves: value 7 and CR-4 (never re-ask a closed question). It does not yet meet
value 8, CR-2, CR-3, CR-5, CR-6 or CR-7 (see conformance/soul_trace.json).

Copy below is draft approved text for the owner to review. It is not LLM output.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Tuple

from src.customer_layer.trust_state_machine import TrustState
from src.domain.lead_facts import KEY_FACTS, STATUS_DECLINED, STATUS_UNKNOWN, questions_asked, record_question
from src.domain.qualification import ASK_ORDER

SELECTOR_STATES = frozenset({TrustState.AWARENESS, TrustState.CURIOSITY, TrustState.EVALUATION, TrustState.TRUST_BUILDING})

QUESTIONS: Dict[str, str] = {
    "crm": "Which system do you use today to keep track of your leads, for example a CRM? It's fine to say you don't have one.",
    "inquiry_volume_band": "Roughly how many inquiries come in each month? A rough range is plenty.",
    "timeline": "Is there a time frame you're aiming for, or are you still exploring? Either is fine.",
    "budget": "Is budget already set aside for something like this, or not yet? \"Not sure\" is a fine answer.",
    "who_decides": "Who else would be involved in a decision like this, or is it mostly up to you?",
    "decision_process": "When you choose a tool like this, what does the process usually look like on your side?",
}

CONTACT_QUESTION = ("If you'd like someone from our team to follow up, what's the best email or phone number "
                    "to reach you? It's optional, and I'd only use it for that.")

ACK_DECLINED = "No problem, we can skip that."
ACK_GENERIC = "Thanks, that helps."
_ACK_CRM = "Thanks, I've noted that you use {tool}."
_ACK_VOLUME = "Thanks, I've noted {band} inquiries a month."

# Only enumerable echoes (so the static audit can list every string this module can emit):
# a known CRM name, or the volume band, never a free-typed value.
_KNOWN_TOOLS = {"hubspot": "HubSpot", "salesforce": "Salesforce", "zoho": "Zoho", "pipedrive": "Pipedrive"}
_BAND_WORDS = {"under_150": "fewer than 150", "150_300": "roughly 150 to 300",
               "300_1000": "roughly 300 to 1,000", "over_1000": "more than 1,000"}

# The visitor is questioning why we ask: explain, offer to skip, do not ask something new.
_WHY_ASKED = re.compile(
    r"\bwhy (?:do|would|are|did) you (?:need|ask|want)\b|\bwhy (?:is|was) that (?:needed|necessary)\b|"
    r"\bwhat do you need (?:that|this|it) for\b|\bwhy does that matter\b|\bwhy (?:are you )?asking\b", re.I)
PURPOSE_EXPLANATION = (
    "Fair question. I ask so I can point you to the right person and not waste your time, and "
    "you're welcome to skip anything, or to ask me whatever is on your mind."
)


# The visitor is asking something (a "?", an interrogative opener, or "tell me / explain ..."). A reply that
# skips their question and starts discovery reads as ignoring them (owner's manual test, 2026-12-16), so the
# selector yields: the old state template runs until the knowledge router (iteration 4) answers or hands off.
_VISITOR_QUESTION = re.compile(
    r"\?|^\s*(?:so\s+|and\s+|but\s+|ok(?:ay)?,?\s+)?(?:what|how|why|who|whom|whose|when|where|which|can|could|does|do|did|is|are|was|were|will|would|should|"
    r"tell me|explain|show me|walk me through|describe)\b|\b(?:i(?:'d| would) like to (?:know|understand)|i(?:'m| am) (?:wondering|curious))\b", re.I)


_UNKNOWN = re.compile(r"\b(?:i )?(?:honestly |really )?(?:don'?t|do not) know\b|\bno idea\b|\bnot sure\b", re.I)


def is_visitor_question(text: str) -> bool:
    """Two words or fewer ("what else", "go on", "why?") is a continuation, not a question to answer."""
    t = text or ""
    return len(t.split()) >= 3 and bool(_VISITOR_QUESTION.search(t))


def is_why_asked(text: str) -> bool:
    return bool(_WHY_ASKED.search(text or ""))


def _safe_tool(raw: Any) -> Optional[str]:
    return _KNOWN_TOOLS.get(str(raw or "").strip().lower())


def _facts_this_turn(metadata: Dict[str, Any], turn: int) -> Dict[str, Dict[str, Any]]:
    return {k: v for k, v in metadata.get(KEY_FACTS, {}).items() if v.get("turn") == turn}


def acknowledgement(metadata: Dict[str, Any], turn: int) -> str:
    fresh = _facts_this_turn(metadata, turn)
    if not fresh:
        return ""
    if any(v["status"] in (STATUS_DECLINED, STATUS_UNKNOWN) for v in fresh.values()):
        return ACK_DECLINED
    tool = _safe_tool(fresh.get("crm_tool", {}).get("value")) if "crm_tool" in fresh else None
    if tool:
        return _ACK_CRM.format(tool=tool)
    band = _BAND_WORDS.get(fresh.get("inquiry_volume_band", {}).get("value"))
    if band:
        return _ACK_VOLUME.format(band=band)
    return ACK_GENERIC


def next_question_field(metadata: Dict[str, Any]) -> Optional[str]:
    asked = {q["field"] for q in questions_asked(metadata)}
    facts = metadata.get(KEY_FACTS, {})
    for f in ASK_ORDER:
        if f == "contact" or f in asked:
            continue
        if f == "inquiry_volume_band" and ("company_size" in facts or f in facts):
            continue
        if f in facts:
            continue
        return f
    return None


def contact_question_due(metadata: Dict[str, Any]) -> bool:
    """Contact is asked last: nothing else is open, and it is not answered or already asked."""
    if next_question_field(metadata) is not None:
        return False
    facts = metadata.get(KEY_FACTS, {})
    if any(k in facts for k in ("contact_email", "contact_phone")):
        return False
    return "contact" not in {q["field"] for q in questions_asked(metadata)}


def select_discovery_reply(
    metadata: Dict[str, Any], trust_state: TrustState, turn: int, visitor_text: str = ""
) -> Optional[Tuple[str, str]]:
    """Return (reply, field) or None to fall back to the state template."""
    if turn > 1 and _WHY_ASKED.search(visitor_text or ""):
        return PURPOSE_EXPLANATION, "purpose"
    if turn <= 1 or trust_state not in SELECTOR_STATES:
        return None
    if is_visitor_question(visitor_text):
        return None
    field = next_question_field(metadata)
    if field is None:
        if not contact_question_due(metadata):
            return None
        field = "contact"
    record_question(metadata, field, turn=turn)
    ack = acknowledgement(metadata, turn)
    if not ack and _UNKNOWN.search(visitor_text or ""):
        ack = ACK_DECLINED  # "I don't know" with nothing pending is still met kindly, never penalised
    text = CONTACT_QUESTION if field == "contact" else QUESTIONS[field]
    return (f"{ack} {text}" if ack else text), field


def all_approved_texts() -> List[str]:
    """Every string this module can emit, for the static audit (sample tool/number)."""
    acks = ["", ACK_DECLINED, ACK_GENERIC]
    acks += [_ACK_CRM.format(tool=t) for t in _KNOWN_TOOLS.values()]
    acks += [_ACK_VOLUME.format(band=b) for b in _BAND_WORDS.values()]
    qs = list(QUESTIONS.values()) + [CONTACT_QUESTION]
    return [PURPOSE_EXPLANATION] + [(f"{a} {q}" if a else q) for q in qs for a in acks]
