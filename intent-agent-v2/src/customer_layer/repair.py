"""Conversation repair (iteration 4): the visitor says the agent missed the point, or asks for a straight answer.

Both are about the conversation, not about the product: no KB lookup, no relay, no discovery question. Copy and patterns are
ported from the scripted widget's REPAIR table (``northstar/scenarios.js``), which the owner has been testing; they are
draft until approved in the backend. Tiers escalate on consecutive repeats and never repeat the same sentence.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional

KEY_REPAIR = "_repair_state"

_PATTERNS = {
    "misunderstood": re.compile(
        r"\b(that'?s|that is|this is) not what i (asked|meant|said|wanted)\b|\bnot what i (asked|meant)\b|"
        r"\byou (didn'?t|did not|don'?t|do not) (answer|understand|get)\b|\bi (didn'?t|did not) ask (that|you that)\b", re.I),
    "straight": re.compile(
        r"\b(straight|direct|honest|short|simple|clear) answer\b|\bjust (answer|tell me)\b|\bget to the point\b|"
        r"\bplease (just )?answer\b|\byes or no\b", re.I),
}

TIERS: Dict[str, List[str]] = {
    "misunderstood": [
        "Sorry, I missed that. What were you hoping I'd answer? A few words is enough.",
        "Let me try again. Is your question about how Northstar works, whether it suits your team, or getting started?",
        "I'm not getting this right. A person can take your question directly, or tell me in different words and I'll try once more.",
    ],
    "straight": [
        "Short version: I'm an AI assistant. I can explain how Northstar works, and I bring in a person for anything that needs a firm answer, like pricing, timing or commitments. What's the one thing you most want answered?",
        "Ask me one specific question. I'll answer it in a sentence, or tell you plainly that a person has to.",
    ],
}


def detect(text: str) -> Optional[str]:
    t = (text or "").replace("\u2019", "'")
    for intent, rx in _PATTERNS.items():
        if rx.search(t):
            return intent
    return None


def reply(metadata: Dict[str, Any], intent: str, turn: int) -> str:
    """Tier n for the n-th consecutive repair of the same kind; a gap of a turn restarts at tier 1."""
    s = metadata.get(KEY_REPAIR) or {}
    n = int(s.get("n", 0)) + 1 if s.get("intent") == intent and int(s.get("turn", -9)) == turn - 1 else 1
    metadata[KEY_REPAIR] = {"intent": intent, "turn": turn, "n": n}
    tiers = TIERS[intent]
    return tiers[min(n, len(tiers)) - 1]


def all_texts() -> List[str]:
    return [t for tiers in TIERS.values() for t in tiers]
