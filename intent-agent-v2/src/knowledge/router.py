"""Knowledge router (iteration 4).

A visitor question is answered from approved text, or honestly not answered. Three outcomes:
- answer:     a KB entry matches -> its approved text (first, then the second sentence if any).
- unverified: the owner's "known unknowns" (pricing, integrations, security ...) -> an honest
              "I don't have a verified answer, a person can" sentence; this is a KB miss, so it opens a relay.
- miss:       it is a question and nothing matches -> an honest no-answer sentence; also opens a relay (owner
              decision: a KB miss triggers relay), once. Later misses get only the short honest line.

CONTENT STATUS: ``fixture_kb.json`` is a FIXTURE generated from the owner's draft KB as wired into the scripted
widget (``northstar/KNOWLEDGE_BASE.md`` K01-K15, status draft). Not approved facts. The extra unverified entries
below use the owner's confirmed "known unknowns" sentences (KNOWLEDGE_BASE.md) with patterns I wrote (proposed).
Matching is deterministic regex; the LLM (later) only replaces the matching, never the answer text.
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from typing import Dict, List, Optional

from src.customer_layer.question_policy import is_visitor_question

_KB_PATH = os.path.join(os.path.dirname(__file__), "fixture_kb.json")

# Owner-confirmed "known unknowns" sentences (KNOWLEDGE_BASE.md); the pricing sentence about scope was approved by the owner on 2026-12-16. Patterns are proposed by me (narrow).
_EXTRA_UNVERIFIED = [
    ("kb_pricing", r"\b(price|prices|pricing|cost|costs|how much|plans?|discounts?|free trial|trial|per (seat|user|month))\b",
     "I don't have verified pricing, and I won't guess. A person on the team can tell you. Pricing usually depends on the scope, like how many inquiries you handle and what you need it to do, so a person can give you a number that fits your situation."),
    ("kb_security", r"\b(security|secure|safe|privacy|compliance|complian\w+|gdpr|soc ?2|iso ?27001|data (storage|retention|residency|location)|retention|encrypt\w*|stored|hosted|hosting)\b",
     "That's one a person should answer directly, so you get it right."),
    ("kb_setup", r"\b(set ?up|implementation|implement|onboarding|roll.?out|go.?live|how long (does|would|will) (it|this|setup|implementation))\b",
     "I can't say how long it would take for your team. A person can look at your situation."),
    ("kb_languages", r"\b(languages?|multilingual|translate|whatsapp|sms|voice|phone channel|channels?)\b",
     "I can't confirm that. A person can."),
    ("kb_contract", r"\b(contracts?|sla|slas|guarantees?|warrant\w+|cancel\w*)\b",
     "That needs a person, and I can't promise anything on it."),
]

# K01 "What the product is" from the owner's draft KB (draft, not approved). Pattern is mine (proposed), checked last.
_K01 = ("kb_product", r"\bwhat (is|does)\b.{0,25}\b(this|northstar|it|the (agent|product|tool))\b|\bwhat do you do\b|\btell me (about|more)\b|\bwhat('?s| is) (this|northstar)\b",
        "Northstar's Lead Intelligence Agent is an AI assistant that has the first conversation with people who show interest in a company's product. It learns what they need, answers what it can, and brings in the right person on the sales team at the right moment.")

MISS_TEXT = "I don't have a verified answer to that, and I won't guess. A person on the team can answer it."
RELAY_TAIL_NOTE = "kb_miss"  # relay reason, see domain/outcomes.py


@dataclass(frozen=True)
class Entry:
    id: str
    kind: str                      # "answer" | "unverified"
    pattern: "re.Pattern[str]"
    replies: List[str]


def _load() -> List[Entry]:
    data = json.load(open(_KB_PATH, encoding="utf-8"))
    out: List[Entry] = []
    # security first: "where is our data stored, can we choose the region?" is a security question, not availability
    for eid, pat, text in _EXTRA_UNVERIFIED:
        if eid == "kb_security":
            out.append(Entry(eid, "unverified", re.compile(pat, re.I), [text]))
    for e in data["entries"]:
        out.append(Entry(e["id"], e["kind"], re.compile(e["pattern"], re.I), list(e["replies"])))
    for eid, pat, text in _EXTRA_UNVERIFIED:
        if eid != "kb_security":
            out.append(Entry(eid, "unverified", re.compile(pat, re.I), [text]))
    out.append(Entry(_K01[0], "answer", re.compile(_K01[1], re.I), [_K01[2]]))
    return out


ENTRIES: List[Entry] = _load()
_BY_ID: Dict[str, Entry] = {e.id: e for e in ENTRIES}


def entry_text(entry: Entry) -> str:
    return " ".join(entry.replies)


def route(text: str) -> Optional[Dict[str, str]]:
    """None when the visitor did not ask anything. Otherwise {kind, id, text}; kind is answer / unverified / miss."""
    if not is_visitor_question(text):
        return None
    t = (text or "").replace("\u2019", "'")
    for e in ENTRIES:
        if e.pattern.search(t):
            return {"kind": e.kind, "id": e.id, "text": entry_text(e)}
    return {"kind": "miss", "id": "kb_miss", "text": MISS_TEXT}


# Soul v2 CR-2 (iteration 5, step 5): an approved answer that a visitor-specific fact would sharpen may be followed by one
# context question. Only answer entries (an unverified one already hands the visitor to a person with its own ask).
# Draft copy and mapping, owner approves.
CONTEXT: Dict[str, "tuple[str, str]"] = {
    "kb_regions": ("region_group", "Which country are you in? That lets me tell you whether it applies to you."),
}


def context_question(entry_id: str) -> Optional["tuple[str, str]"]:
    return CONTEXT.get(entry_id)


def all_texts() -> List[str]:
    out = [entry_text(e) for e in ENTRIES] + [MISS_TEXT]
    out += [entry_text(_BY_ID[i]) + " " + q for i, (_, q) in CONTEXT.items()]
    return out
