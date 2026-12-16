"""Approved copy for outcome events (iteration 3, step 3). DRAFT: owner approves wording.

Rules: relay is the only copy allowed a time ("within 24 hours", owner decision amending R32),
and only when it can be kept (a rep needs contact). Qualified copy makes no time promise
(R32 stands). Disqualified copy is honest, soft, respects the visitor's time, invites them back,
and treats contact as optional (owner, 2026-12-15 and 2026-12-16).
"""

from __future__ import annotations

from typing import Final, List

RELAY_ALSO: Final[str] = "You're welcome to keep asking me questions in the meantime."
_ASK_CONTACT: Final[str] = ("What's the best email or phone number for them to reach you? "
                           "It's optional, and you can skip it.")

_LEAD_IN = {
    "unsure_after_questions": "I can't tell for sure whether this is the right fit, so I've asked a person on our team to look at what you've shared.",
    "ready_to_sign_signals_missing": "Good to hear you're close to a decision. I don't have everything a person would need to confirm it, so I've asked someone on our team to take a look.",
    "leave_intent": "Thanks for your time. I've asked a person on our team to follow up with you.",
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


def idle_copy(*, has_contact: bool) -> str:
    if has_contact:
        return f"{IDLE_LEAD_IN} {_WITH_CONTACT} {RELAY_ALSO}"
    return f"{IDLE_LEAD_IN} {_WITHOUT_CONTACT} {RELAY_ALSO}"


def kb_miss_copy(answer_text: str, *, has_contact: bool) -> str:
    """First KB miss in a session: the honest no-answer sentence (from the knowledge router), then the relay promise."""
    lead = f"{answer_text} I've asked a person on our team to follow up with you."
    if has_contact:
        return f"{lead} {_WITH_CONTACT} {RELAY_ALSO}"
    return f"{lead} {_WITHOUT_CONTACT} {_ASK_CONTACT} {RELAY_ALSO}"


def relay_copy(reason: str, *, has_contact: bool) -> str:
    lead = _LEAD_IN[reason]
    if has_contact:
        return f"{lead} {_WITH_CONTACT} {RELAY_ALSO}"
    return f"{lead} {_WITHOUT_CONTACT} {_ASK_CONTACT} {RELAY_ALSO}"


def all_texts() -> List[str]:
    from src.knowledge.router import all_texts as _kb_texts  # local: avoid an import cycle
    out = [kb_miss_copy(t, has_contact=c) for t in _kb_texts() for c in (True, False)]
    out += [QUALIFIED_COPY, DISQUALIFIED_COPY, idle_copy(has_contact=True), idle_copy(has_contact=False)]
    for r in _LEAD_IN:
        out += [relay_copy(r, has_contact=True), relay_copy(r, has_contact=False)]
    return out
