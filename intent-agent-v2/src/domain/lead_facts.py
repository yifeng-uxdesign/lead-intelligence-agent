"""Conversation memory: facts the visitor gave, with source, turn and evidence.

Iteration 3, step 1 (roadmap step 5, owner rules R4, R38 to R40, R43; soul value 7).

What this is: a rep-internal record of what the visitor *told us*, so later steps
(qualification evaluator, question policy) can use it and a question is never asked
twice. What it is not: it never feeds a customer reply yet, and it never decides
anything. It is memory, not judgment.

Rules implemented here:
- R39 unknown is an answer: ``declined`` and ``unknown`` are stored as such, never as
  "no", and never erase an earlier stated value.
- R40 conflicts: a different later value replaces the current one, keeps the earlier
  one in ``history`` and sets ``conflict`` so a person can look at it. The agent never
  confronts the visitor.
- R43 every value carries its source, turn and a verbatim evidence quote.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

KEY_FACTS = "facts"
KEY_QUESTIONS_ASKED = "questions_asked"
KEY_PENDING_QUESTION = "pending_question"

STATUS_STATED = "stated"
STATUS_DECLINED = "declined"
STATUS_UNKNOWN = "unknown"

SOURCE_CUSTOMER = "customer_stated"

# Outcomes of record_fact.
NEW, UNCHANGED, UPDATED, CONFLICT, IGNORED = "new", "unchanged", "updated", "conflict", "ignored"


def _facts(metadata: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
    return metadata.setdefault(KEY_FACTS, {})


def record_fact(
    metadata: Dict[str, Any],
    field: str,
    value: Any,
    *,
    turn: int,
    evidence: str = "",
    status: str = STATUS_STATED,
    source: str = SOURCE_CUSTOMER,
) -> str:
    facts = _facts(metadata)
    cur = facts.get(field)
    entry = {"value": value, "status": status, "source": source, "turn": turn,
             "evidence": evidence, "conflict": False, "history": []}

    if cur is None:
        facts[field] = entry
        return NEW

    # R39: declined / unknown never erase a stated value; a stated value always beats them.
    if status != STATUS_STATED:
        if cur["status"] == STATUS_STATED:
            return IGNORED
        if cur["status"] == status:
            return UNCHANGED
        facts[field] = {**entry, "history": cur["history"] + [_snapshot(cur)]}
        return UPDATED

    if cur["status"] != STATUS_STATED:
        facts[field] = {**entry, "history": cur["history"] + [_snapshot(cur)]}
        return UPDATED
    if cur["value"] == value:
        return UNCHANGED
    facts[field] = {**entry, "conflict": True, "history": cur["history"] + [_snapshot(cur)]}
    return CONFLICT


def _snapshot(entry: Dict[str, Any]) -> Dict[str, Any]:
    return {k: entry[k] for k in ("value", "status", "source", "turn", "evidence")}


def facts_snapshot(metadata: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
    return {k: {**v, "history": list(v["history"])} for k, v in metadata.get(KEY_FACTS, {}).items()}


def stated_value(metadata: Dict[str, Any], field: str) -> Optional[Any]:
    e = metadata.get(KEY_FACTS, {}).get(field)
    return e["value"] if e and e["status"] == STATUS_STATED else None


def is_answered(metadata: Dict[str, Any], field: str) -> bool:
    """R4/R6/R39: stated, declined and unknown all close a question."""
    return field in metadata.get(KEY_FACTS, {})


def record_question(metadata: Dict[str, Any], field: str, *, turn: int) -> None:
    """Remember that a question about ``field`` was asked and is awaiting an answer.

    Nothing in config A asks field-specific questions yet (that is the question policy);
    this is the seam it will use.
    """
    asked: List[Dict[str, Any]] = metadata.setdefault(KEY_QUESTIONS_ASKED, [])
    asked.append({"field": field, "turn": turn})
    metadata[KEY_PENDING_QUESTION] = field


def questions_asked(metadata: Dict[str, Any]) -> List[Dict[str, Any]]:
    return [dict(q) for q in metadata.get(KEY_QUESTIONS_ASKED, [])]


def pending_question(metadata: Dict[str, Any]) -> Optional[str]:
    return metadata.get(KEY_PENDING_QUESTION)


def clear_pending_question(metadata: Dict[str, Any]) -> None:
    metadata[KEY_PENDING_QUESTION] = None
