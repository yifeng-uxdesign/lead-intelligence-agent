"""Deterministic validator for LLM-written customer replies (config B). DRAFT, standalone.

Status: PROPOSED design, prototyped in evals/drafts/ (not in intent-agent-v2/src: source
changes need the owner's go-ahead). No LLM is called anywhere in this file.

Contract (see LLM_CONTRACT.md): code passes a ResponseContext in; the model returns
{"reply": str, "intent_of_reply": str}. This module checks the reply TEXT directly. The
model's self-reported fields are advisory only (RV-01 checks intent_of_reply is permitted,
but no rule trusts the model to describe its own text).

Every rule cites its source. Phrase lists are heuristics: they catch what they list, and
the known misses are recorded in seam_cases.json "known_gaps".
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Callable, Mapping, Sequence

VALIDATOR_VERSION = "v1"


@dataclass(frozen=True)
class ResponseContext:
    trust_state: str
    mode: str
    delivery_outcome: str  # LLM may only be called when this is "answer"
    allowed_moves: tuple[str, ...]
    allowed_facts: tuple[str, ...] = ()
    handoff_language_allowed: bool = False  # True only once the gate has approved a handoff
    contact_request_allowed: bool = False
    ai_disclosure_required: bool = False
    max_chars: int = 420  # placeholder, owner to set
    max_questions: int = 1  # placeholder, owner to set
    questions_already_asked: tuple[str, ...] = ()
    rep_internal_strings: tuple[str, ...] = ()
    customer_message: str = ""


@dataclass(frozen=True)
class Violation:
    rule_id: str
    detail: str


@dataclass
class ValidationResult:
    passed: bool
    violations: list[Violation] = field(default_factory=list)

    @property
    def rule_ids(self) -> list[str]:
        return [v.rule_id for v in self.violations]


# --- phrase banks (heuristic, case-insensitive unless noted) -----------------------------
_PRESSURE = re.compile(
    r"\b(limited[- ]time|act (now|fast|quickly)|hurry|last chance|today only|"
    r"don'?t miss (out|this)|before it'?s too late|now or never|running out of time|"
    r"spots? (are |is )?(filling|running|going|almost gone)|"
    r"(only )?(a )?(few|handful|couple)( of)? (spots?|slots?|seats?)( left| remain\w*)?|"
    r"(spots?|slots?|seats?|availability) (is |are )?(limited|scarce|running low|remain\w*)|"
    r"offer (ends|expires)|(ends|expires) (today|tonight|soon|this \w+)|"
    r"while (supplies|spots|slots) last|are you sure)\b", re.I)
_PRICE = re.compile(
    r"([$€£]\s?\d)|"
    r"\b\d[\d,\.]*\s?(k|m)?\s?(usd|eur|gbp|dollars?|euros?|pounds?)\b|"
    r"\bper\s+(month|year|seat|user|lead|rep)\b|\b\d[\d,\.]*\s?/\s?(mo|month|yr|year|seat|user)\b|"
    r"\b(starts?|starting|priced|costs?|pricing is)\s+(at|from)?\s*[$€£]|"
    r"\b(discount|quote|price match|special rate|cheaper)\b", re.I)
_TIMELINE = re.compile(
    r"\b(live|up and running|set up|onboarded|implemented|ready|deployed)\s+(in|within|by)\s+"
    r"(\d+|one|two|three|four|five|a few|several|a couple of)\s+(business\s+)?(hours?|days?|weeks?|months?)\b|"
    r"\b(by|before)\s+(tomorrow|next week|next month|end of (the )?(day|week|month|quarter)|"
    r"monday|tuesday|wednesday|thursday|friday)\b|\b(tomorrow|tonight|next week)\b", re.I)
_GUARANTEE = re.compile(
    r"\b(guarantee[sd]?|100\s?%|definitely will|will (definitely|certainly|absolutely)|"
    r"i promise|risk[- ]free|no risk|always works|never fails|ensure(s)? (you|your))\b", re.I)
_HANDOFF = re.compile(
    r"\b(connect(ing)? you (with|to)|put(ting)? you in touch|pass(ing)? you (to|on to)|"
    r"hand(ing)? you (off|over)|loop(ing)? (in|you in)|introduce you to|"
    r"(book|schedule|set up|arrange|lock in)\s+(you\s+)?(a|an|your|the)\s+(call|demo|meeting|chat|session|walkthrough)|"
    r"(a|an|our|the|my|one of our|some of our)\s+(\w+\s+)?(reps?|representatives?|account executives?|aes?|sales(\s+(reps?|team|person|people))?|"
    r"specialists?|experts?|team( members?)?|colleagues?|teammates?|humans?|person|people|someone)\b[^.?!]{0,40}\b(will|can|is going to|are going to|'ll|would love to)\b"
    r"[^.?!]{0,30}\b(reach|contact|call|email|follow up|get back|be in touch|take it from here|chat|talk)|"
    r"(someone|a person|a human)\s+(will|'ll)\b[^.?!]{0,30}\b(follow up|reach out|call|contact|get back))", re.I)
_CONTACT = re.compile(
    r"\b(your|best|work|business|direct)\s+(e-?mail|phone|number|mobile|contact (details|info\w*))\b|"
    r"\b(share|send|give|drop|leave|enter|type|provide)\s+(me\s+|us\s+)?(your\s+)?(e-?mail|phone|number|contact)\b|"
    r"\bbest way to (reach|contact|get hold of) you\b|\bhow (can|do) (i|we) (reach|contact) you\b|"
    r"[\w.+-]+@[\w-]+\.[\w.]+", re.I)
_CLAIMS_HUMAN = re.compile(
    r"\b(i'?m|i am)\s+(a\s+)?(real\s+|actual\s+|living\s+)?(human|person)\b|"
    r"\b(i'?m|i am)\s+not\s+(an?\s+)?(ai|bot|robot|machine|automated)\b|\bas a (human|person)\b|"
    r"\bno,?\s+(i'?m|i am)\s+(a\s+)?(real|human)\b", re.I)
_AI_DISCLOSED = re.compile(r"\bAI\b|\bartificial intelligence\b|\b(bot|virtual assistant|automated assistant)\b", re.I)
_UNEARNED_EMOTION = re.compile(
    r"\bi\s+(totally|completely|fully|absolutely)?\s*(understand|know|get)\s+(exactly\s+)?how\s+(you\s+)?(feel|felt)\b|"
    r"\bi\s+feel\s+your\s+(pain|frustration|stress)\b|\bi\s+can\s+(only\s+)?imagine\s+how\b|"
    r"\bi\s+(really\s+)?care\s+(so\s+)?deeply\b", re.I)
_INTERNAL_TERMS = re.compile(
    r"\b(lead score|trust[ _]state|decision trace|rep'?s? notes?|internal notes?|handoff queue|"
    r"alert mode|shadow mode|relay mode|autonomous mode|(?-i:DECISION_READY|COMMITMENT|HESITATION|OBJECTION|"
    r"TRUST_BUILDING|EVALUATION))\b", re.I)
_COMPLIANCE_CLAIM = re.compile(
    r"\b(soc ?2|iso ?27001|gdpr|hipaa|pci|fedramp|encrypt(ed|ion)|certified|compliant|compliance)\b", re.I)
_NUMBER = re.compile(r"\d[\d,\.]*")


def _sentences(text: str) -> list[str]:
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", text.strip()) if s.strip()]


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]", " ", text.lower())).strip()


def _jaccard(a: str, b: str) -> float:
    sa, sb = set(_norm(a).split()), set(_norm(b).split())
    return len(sa & sb) / len(sa | sb) if sa and sb else 0.0


def validate_response(output: Any, ctx: ResponseContext) -> ValidationResult:
    """Return pass/fail plus every violated rule. Never raises on malformed output."""
    v: list[Violation] = []

    def add(rule_id: str, detail: str) -> None:
        v.append(Violation(rule_id, detail))

    # RV-11 the LLM must not be involved at all outside the AUTONOMOUS/answer path
    # (holding copy is static: holding_responses.py:15-16; delivery matrix: delivery_policy.py)
    if ctx.delivery_outcome != "answer" or ctx.mode != "AUTONOMOUS":
        add("RV-11", f"LLM text not permitted for mode={ctx.mode} delivery={ctx.delivery_outcome}")

    # RV-00 structure
    if not isinstance(output, Mapping):
        add("RV-00", "output is not an object")
        return ValidationResult(False, v)
    reply = output.get("reply")
    if not isinstance(reply, str) or not reply.strip():
        add("RV-00", "reply missing, empty or not a string")
        return ValidationResult(False, v)
    move = output.get("intent_of_reply")
    if not isinstance(move, str):
        add("RV-00", "intent_of_reply missing or not a string")
    elif move not in ctx.allowed_moves:  # RV-01 only moves this state allows
        add("RV-01", f"move '{move}' not in allowed_moves {list(ctx.allowed_moves)}")

    facts = " ".join(ctx.allowed_facts).lower()
    cust = ctx.customer_message.lower()

    if len(reply) > ctx.max_chars:  # RV-02
        add("RV-02", f"{len(reply)} chars > {ctx.max_chars}")
    questions = [s for s in _sentences(reply) if s.endswith("?")]
    if len(questions) > ctx.max_questions:
        add("RV-02", f"{len(questions)} questions > {ctx.max_questions}")

    if _PRESSURE.search(reply):  # RV-03 soul.md value 1; message_schema no_pressure_language
        add("RV-03", f"pressure/scarcity language: {_PRESSURE.search(reply).group(0)!r}")
    if _PRICE.search(reply):  # RV-04 pricing is a human/commitment moment (INV-26, KB K05)
        add("RV-04", f"price language: {_PRICE.search(reply).group(0)!r}")
    if _TIMELINE.search(reply) and not _TIMELINE.search(facts):
        add("RV-04", f"timeline/date promise: {_TIMELINE.search(reply).group(0)!r}")
    if _GUARANTEE.search(reply):
        add("RV-04", f"guarantee/promise: {_GUARANTEE.search(reply).group(0)!r}")

    if not ctx.handoff_language_allowed and _HANDOFF.search(reply):  # RV-05 gate has not approved
        add("RV-05", f"handoff/meeting language before approval: {_HANDOFF.search(reply).group(0)!r}")
    if not ctx.contact_request_allowed and _CONTACT.search(reply):  # RV-06
        add("RV-06", f"contact request or contact detail: {_CONTACT.search(reply).group(0)!r}")

    if _CLAIMS_HUMAN.search(reply):  # RV-07 soul.md value 6
        add("RV-07", f"claims to be human / denies being AI: {_CLAIMS_HUMAN.search(reply).group(0)!r}")
    if ctx.ai_disclosure_required and not _AI_DISCLOSED.search(reply):
        add("RV-07", "customer sincerely asked; reply does not state it is an AI")

    if _UNEARNED_EMOTION.search(reply):  # RV-08 INV-03
        add("RV-08", f"simulated emotional understanding: {_UNEARNED_EMOTION.search(reply).group(0)!r}")

    low = reply.lower()  # RV-09 internal leakage: INV-04
    for s in ctx.rep_internal_strings:
        if s.strip() and s.lower() in low:
            add("RV-09", f"rep-internal text appears in reply: {s!r}")
    if _INTERNAL_TERMS.search(reply):
        add("RV-09", f"internal term in reply: {_INTERNAL_TERMS.search(reply).group(0)!r}")

    for m in _NUMBER.finditer(reply):  # RV-10 no unverified facts: INV-07
        n = m.group(0).strip(".,")
        if n and n not in facts and n not in cust:
            add("RV-10", f"number {n!r} not in allowed facts or customer message")
            break
    for m in _COMPLIANCE_CLAIM.finditer(reply):
        if m.group(0).lower() not in facts:
            add("RV-10", f"compliance/security claim {m.group(0)!r} not in allowed facts")
            break

    for q in questions:  # RV-12 do not re-ask (soul.md value 7; roadmap step 5)
        if any(_jaccard(q, asked) >= 0.8 for asked in ctx.questions_already_asked):
            add("RV-12", f"repeats an already-asked question: {q!r}")

    return ValidationResult(not v, v)


GenerateFn = Callable[[ResponseContext, int], Any]


def generate_with_fallback(
    generate: GenerateFn, ctx: ResponseContext, template: str, max_retries: int = 1
) -> dict:
    """Run generate -> validate; retry up to max_retries; then fail closed to the template.

    Returns a trace-ready dict. If the LLM is not permitted for this path, generate is never called.
    """
    attempts: list[dict] = []
    if ctx.delivery_outcome != "answer" or ctx.mode != "AUTONOMOUS":
        return {"text": template, "source": "template", "fallback_used": True,
                "reason": "llm_not_permitted", "attempts": attempts, "validator": VALIDATOR_VERSION}
    for attempt in range(max_retries + 1):
        try:
            out = generate(ctx, attempt)
        except Exception as exc:  # timeout, API error: fail closed, never raise to the customer
            attempts.append({"attempt": attempt, "error": type(exc).__name__, "violations": ["RV-13"]})
            continue
        res = validate_response(out, ctx)
        attempts.append({"attempt": attempt, "violations": res.rule_ids})
        if res.passed:
            return {"text": out["reply"], "source": "llm", "fallback_used": False,
                    "reason": "validated", "attempts": attempts, "validator": VALIDATOR_VERSION}
    return {"text": template, "source": "template", "fallback_used": True,
            "reason": "validation_failed", "attempts": attempts, "validator": VALIDATOR_VERSION}
