"""Approved copy for outcome events (iteration 3, step 3). DRAFT: owner approves wording.

Rules: relay is the only copy allowed a time ("within 24 hours", owner decision amending R32),
and only when it can be kept (a rep needs contact). Qualified copy makes no time promise
(R32 stands). Disqualified copy is honest, soft, respects the visitor's time, invites them back,
and treats contact as optional (owner, 2026-12-15 and 2026-12-16).
"""

from __future__ import annotations

from typing import Final, List, Tuple

RELAY_ALSO: Final[str] = "You're welcome to keep asking me questions in the meantime."
_ASK_CONTACT: Final[str] = ("What's the best email or phone number for them to reach you? "
                           "It's optional, and you can skip it.")

_LEAD_IN = {
    "unsure_after_questions": "I can't tell for sure whether this is the right fit, so I've asked a person on our team to look at what you've shared.",
    "ready_to_sign_signals_missing": "Good to hear you're close to a decision. I don't have everything a person would need to confirm it, so I've asked someone on our team to take a look.",
    "leave_intent": "Thanks for your time. I've asked a person on our team to follow up with you.",
    "send_request": "I can't send files or documents myself, so I've asked a person on our team to send what you're asking for.",
    "fit_clear_needs_person": "Thanks, that gives me a clear picture, and a person on our team is the best next step, so I've asked someone to follow up with you.",
}

# Contact question closed (declined or already asked, soul v2 value 3 and CR-4): no re-ask and no time promise,
# because nobody can follow up without a channel. DRAFT copy, owner approves wording.
CLOSED_LINE: Final[str] = "That's fine, you don't need to share contact details. I'm here whenever you need help."
_NOTED = {
    "unsure_after_questions": "I can't tell for sure whether this is the right fit, so I've noted what you've shared for a person on our team to look at.",
    "ready_to_sign_signals_missing": "Good to hear you're close to a decision. I don't have everything a person would need to confirm it, so I've noted this for someone on our team to take a look.",
    "leave_intent": "Thanks for your time. I've noted what you shared for our team.",
    "send_request": "I can't send files or documents myself, so I've noted your request for a person on our team.",
    "fit_clear_needs_person": "Thanks, that gives me a clear picture. I've noted it for our team.",
}

_WITH_CONTACT = "They'll follow up within 24 hours."
_WITHOUT_CONTACT = "Once you share how to reach you, they'll follow up within 24 hours."

QUALIFIED_COPY: Final[str] = ("Thanks, that's everything I need. I've passed what you shared to our team, "
                              "and a person will take it from here. " + RELAY_ALSO)

DISQUALIFIED_COPY: Final[str] = (
    "I want to be honest with you: from what you've told me, our product may not be the right fit "
    "for your situation right now. I'd rather say that than take more of your time. If anything "
    "changes on your side, you're very welcome to come back. If you'd like to be in touch later, "
    "you can leave an email, but that's entirely optional."
)


# Idle (visitor went quiet): same relay promise, no question (they are not looking at the screen).
IDLE_LEAD_IN: Final[str] = "It looks like you stepped away, so I've asked a person on our team to follow up with you."


IDLE_NOTED: Final[str] = "It looks like you stepped away, so I've noted our conversation for our team."


def idle_copy(*, has_contact: bool, contact_closed: bool = False) -> str:
    if not has_contact and contact_closed:
        return f"{IDLE_NOTED} {CLOSED_LINE}"
    if has_contact:
        return f"{IDLE_LEAD_IN} {_WITH_CONTACT} {RELAY_ALSO}"
    return f"{IDLE_LEAD_IN} {_WITHOUT_CONTACT} {RELAY_ALSO}"


def kb_miss_copy(answer_text: str, *, has_contact: bool, contact_closed: bool = False, topics: Tuple[str, ...] = ()) -> str:
    """First KB miss in a session: the honest no-answer sentence (from the knowledge router), then the relay promise."""
    if not has_contact and contact_closed:
        return f"{answer_text} I've noted your question for our team. {CLOSED_LINE} {RELAY_ALSO}"
    lead = f"{answer_text} I've asked a person on our team to follow up with you."
    if has_contact:
        return f"{lead} {_WITH_CONTACT} {RELAY_ALSO}"
    return f"{lead} {recap(topics)} {_WITHOUT_CONTACT} {_ASK_CONTACT} {RELAY_ALSO}"


def recap(topics: Tuple[str, ...]) -> str:
    """Soul v2 CR-5: say what will be passed to the rep before asking how to reach the visitor.

    Names topics, never values, and only topics the visitor stated (the same ones the rep's facts hold)."""
    if not topics:
        return "I'll pass on our conversation."
    names = ", ".join(topics[:-1]) + (" and " if len(topics) > 1 else "") + topics[-1]
    return f"I'll pass on what you've shared about {names}."


def relay_copy(reason: str, *, has_contact: bool, contact_closed: bool = False, topics: Tuple[str, ...] = ()) -> str:
    if not has_contact and contact_closed:
        return f"{_NOTED[reason]} {CLOSED_LINE} {RELAY_ALSO}"
    lead = _LEAD_IN[reason]
    if has_contact:
        return f"{lead} {_WITH_CONTACT} {RELAY_ALSO}"
    return f"{lead} {recap(topics)} {_WITHOUT_CONTACT} {_ASK_CONTACT} {RELAY_ALSO}"


def _topic_sets() -> List[Tuple[str, ...]]:
    """Every subset of the recap topics, in their fixed order (2^7 = 128), so the static audit sees every recap."""
    from itertools import combinations
    from src.domain.outcomes import RECAP_TOPICS
    labels = [lab for _, lab in RECAP_TOPICS]
    return [c for n in range(len(labels) + 1) for c in combinations(labels, n)]


def all_texts() -> List[str]:
    from src.knowledge.router import all_texts as _kb_texts  # local: avoid an import cycle
    sets = _topic_sets()
    out = [kb_miss_copy(t, has_contact=False, topics=ts) for t in _kb_texts() for ts in sets]
    out += [kb_miss_copy(t, has_contact=True) for t in _kb_texts()]
    out += [kb_miss_copy(t, has_contact=False, contact_closed=True) for t in _kb_texts()]
    out += [QUALIFIED_COPY, DISQUALIFIED_COPY, idle_copy(has_contact=True), idle_copy(has_contact=False),
            idle_copy(has_contact=False, contact_closed=True)]
    for r in _LEAD_IN:
        out += [relay_copy(r, has_contact=True), relay_copy(r, has_contact=False, contact_closed=True)]
        out += [relay_copy(r, has_contact=False, topics=ts) for ts in sets]
    return out
