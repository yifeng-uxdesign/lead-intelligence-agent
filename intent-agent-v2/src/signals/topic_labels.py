"""Descriptive topic labels for one visitor message (iteration 5b).

Why: the owner's scenarios (evals/inputs/scenarios_v0.yaml) name finer signals than ``LeadSignals`` carried, so 41 config A
extraction checks had no counterpart. These labels give them one.

What they are NOT: they decide nothing. A label is evidence for the rep and the eval; handoff, mode and replies are still
decided by the existing triggers, the KB router and the outcome rules. Labels are lexical (rule-based v1) and will be
replaced by the interpreter's frozen label set (roadmap step 7); the names are kept the owner's, so the swap is invisible.

Honesty note: lexical labels overfit to the phrasings they were written against. They are measured on
``conformance/heldout_labels.json`` (different wording, written first, report-only). A label that is not matched here is
simply absent; absence never means "the visitor did not say it".
"""

from __future__ import annotations

import re
from typing import Dict, FrozenSet, Tuple

from src.signals.fact_extractor import extract_facts

_I = re.IGNORECASE
_TIME = r"(?:within|in|by)\s+(?:the\s+next\s+)?(?:\w+\s+){0,2}?(?:days?|weeks?|months?|quarter)\b"

_RULES: Dict[str, Tuple["re.Pattern[str]", ...]] = {k: tuple(re.compile(p, _I) for p in v) for k, v in {
    # --- security and compliance (known unknowns: the KB answers honestly, see knowledge/router.py) ---
    "security_question": (r"\b(security|secure|encrypt\w*|privacy|data protection|protected)\b",),
    "certification_question": (r"\b(soc ?2|iso ?27001|hipaa|pci|fedramp|certif\w+|attestation)\b",),
    "data_residency_question": (r"\bdata (residency|center|centre|location)\b", r"\b(where|which country)\b[^.?!]{0,50}\b(data|stored|kept|hosted)\b",
                                r"\b(keep|store|host)\w*\b[^.?!]{0,30}\bdata\b[^.?!]{0,30}\b(in|where)\b"),
    "third_party_llm_question": (r"\b(third[- ]party|outside|external)\b[^.?!]{0,30}\b(llm|ai|model|vendor|provider)s?\b",
                                 r"\b(openai|anthropic|llm|language models?|sub[- ]?processors?)\b"),
    "documentation_request": (r"\b(send|share|email|give|provide)\b[^.?!]{0,30}\b(security|compliance|technical)\b[^.?!]{0,20}\b(docs?|documentation|whitepaper|white paper|report)\b",
                              r"\b(security|compliance)\s+(docs?|documentation|whitepaper|white paper)\b"),
    # --- pricing and implementation ---
    "pricing_model_question": (r"\b(per|by)\s+(lead|seat|user|usage|inquiry|conversation|month)\b", r"\bpricing (model|structure|plans?)\b",
                               r"\b(usage|seat|subscription)[- ]based\b", r"\b(flat|monthly|annual)\b[^.?!]{0,15}\b(fee|rate|pric\w+|price)\b",
                               r"\bbill\w*\b[^.?!]{0,25}\b(usage|users?|seats?)\b"),
    "implementation_timeline_question": (r"\bhow long\b[^.?!]{0,40}\b(implement\w*|onboard\w*|set ?up|roll ?out|go live|live|integrat\w+)\b",
                                         r"\b(implementation|onboarding|set ?up|rollout)\s+(time|timeline|takes?)\b", r"\btypical (onboarding|implementation|setup)\b"),
    "implementation_date_request": (r"\b(go|be|get)\s+(live|running|started)\b[^.?!]{0,30}\b(next|this)\s+(week|month|quarter)\b",
                                    r"\b(up and running|live|running)\b[^.?!]{0,25}\b(by|next|this)\b[^.?!]{0,15}\b(week|month|quarter|start)\b",
                                    r"\bstart(ed)?\s+next\s+(week|month)\b"),
    "rollout_guarantee_request": (rf"\b(guarantee|promise|commit(ment)? to)\b[^.?!]{{0,50}}\b(rollout|roll-out|go[- ]?live|live|launch|implementation|delivery|deliver)\b",
                                  rf"\b(guarantee|promise|commit)\b[^.?!]{{0,50}}{_TIME}"),
    "commitment_language": (r"\b(guarantee|promise|commit)\w*\b[^.?!]{0,50}\b(rollout|go[- ]?live|live|launch|implementation|deliver\w*)\b",
                            rf"\b(guarantee|promise|commit)\w*\b[^.?!]{{0,50}}{_TIME}", r"\bin writing\b", r"\bwritten (guarantee|commitment|promise)\b"),
    "cost_concern": (r"\b(more|too|very|significantly)\s+expensive\b", r"\bcost\w*\s+(more|too much)\b", r"\bcan'?t afford\b(?![^.?!]{0,30}disrupt)"),
    # --- accountability and explanation ---
    "accountability_question": (r"\b(who|what)\b[^.?!]{0,30}\b(accountable|responsible|liable|takes? responsibility)\b",
                                r"\b(accountable|responsible|liable|responsibility)\b[^.?!]{0,40}\b(wrong|bad|mistake|error|miss\w*|lose|lost|deal)\b"),
    "evidence_transparency_request": (r"\b(see|look at|view|show me|share)\b[^.?!]{0,40}\b(evidence|what it (used|based)|based (its|the) (call|decision) on|reasoning)\b",
                                      r"\bshow me what\b[^.?!]{0,30}\b(based|used|decid\w+)\b"),
    "explainability_concern": (r"\bblack[- ]?box\b", r"\b(understand|explain)\w*\b[^.?!]{0,25}\bwhy\b[^.?!]{0,30}\b(scor\w+|qualif\w+|decid\w+|flag\w*)\b",
                               r"\bcan'?t explain itself\b"),
    "false_positive_concern": (r"\bwhat (?:if|happens if)\b[^.?!]{0,50}\b(qualif\w+|flag\w*|mark\w*|score\w*|rate\w*)\b[^.?!]{0,60}\b(but|turn\w* out|actually|no budget|unqualified|wrong)\b",),
    "budget_authority_concern": (r"\b(no|without)\s+budget\b[^.?!]{0,20}\b(or|and)\b[^.?!]{0,20}\b(authority|sign[- ]?off|approval|decision)",),
    "rep_adoption_problem": (r"\b(reps?|sdrs?|sales team|team)\b[^.?!]{0,30}\b(ignor\w+|stopped using|don'?t use|never used|abandon\w*)\b",),
    # --- how the buyer works today ---
    "triage_capacity_pain": (r"\b(can'?t|cannot|unable to)\s+keep up\b", r"\boverwhelm\w*\b", r"\bget(ting)? through the queue\b",
                             r"\btoo (much|many)\b[^.?!]{0,30}\b(sorting|triag\w+|reviewing|leads)\b", r"\bspend\w*\s+too much time\b[^.?!]{0,30}\b(sort\w*|review\w*|triag\w+)\b"),
    "manual_triage": (r"\bmanual(ly)?\b", r"\bby hand\b", r"\b(sort\w*|review\w*|read\w*)\b[^.?!]{0,25}\b(every|each)\s+lead\b"),
    "response_time_pain": (r"\b(wait\w*|sit\w*|sat)\b[^.?!]{0,30}\b(a|one)\s+(full\s+)?day\b", r"\btake\w*\s+too long to (get back|respond|reply)\b",
                           r"\bslow (to )?(respond|response|reply)\b"),
    "process_unstructured": (r"\bshared (inbox|mailbox)\b", r"\bno (formal )?process\b", r"\binformally\b", r"\bad[- ]?hoc\b"),
    "process_fit_question": (r"\b(our|my)\s+(current\s+)?(process|workflow)\b[^.?!]{0,30}\b(suitable|a (good )?(fit|match)|right for)\b",
                             r"\b(workflow|process)\b[^.?!]{0,20}\b(even )?a (match|fit)\b"),
    "routing_disruption_concern": (r"\b(disrupt\w*|break\w*|interrupt\w*)\b[^.?!]{0,40}\b(rout\w+|lead flow|process)\b", r"\brout\w+\b[^.?!]{0,30}\b(disrupt\w*|break\w*|risk)\b"),
    "data_collection_question": (r"\bwhat (data|information|info|details)\b[^.?!]{0,40}\b(collect\w*|gather\w*|capture\w*|ask)\b",),
    # --- interest and fit ---
    "active_evaluation": (r"\b(evaluat\w+|comparing|looking at|shortlist\w*)\b",),
    "interest_expressed": (r"\b(looks?|sounds?|seems?)\s+(really\s+)?(promising|interesting|useful|great|good)\b", r"\bI (really )?like\b", r"\b(really )?useful\b"),
    "fit_challenge": (r"\bwhy\b[^.?!]{0,12}\b(wouldn'?t|isn'?t|not)\b[^.?!]{0,20}\b(fit|right|good|match)\b",),
    "willingness_to_pay": (r"\b(willing|happy|able|prepared) to pay\b", r"\bwe can (pay|afford)\b"),
    "crm_present": (r"\b(our|existing|current)\b[^.?!]{0,20}\b(salesforce|hubspot|pipedrive|zoho|dynamics|close\.com|freshsales)\b",),
    "company_size_small": (r"\b(tiny|small|young|early[- ]stage)\s+(team|startup|company|business)\b", r"\bstart[- ]?up\b", r"\bteam of (\w+)\b(?<!hundred)", r"\b(three|two|four|five|six|seven|eight|nine|ten|\d)\s+(founders|people|of us)\b"),
    "enterprise_scale": (r"\b(global|multinational|enterprise|fortune \d+)\b", r"\b\d[\d,]{3,}\s+(employees|staff)\b", r"\bacross \d{2,}\s+countries\b"),
}.items()}

# "team of six" is small only for a small number; keep the word list narrow and let a larger count fall through.
_SMALL_TEAM = re.compile(r"\bteam of (\w+)\b", _I)
_BIG_WORDS = {"hundred", "thousand", "hundreds", "thousands"}


def topic_labels(text: str) -> Tuple[str, ...]:
    """Sorted labels present in ``text``. Never raises; empty for empty text."""
    t = (text or "").replace("\u2019", "'").strip()
    if not t:
        return ()
    found = {name for name, rxs in _RULES.items() if any(rx.search(t) for rx in rxs)}
    m = _SMALL_TEAM.search(t)
    if m and m.group(1).lower() in _BIG_WORDS:
        found.discard("company_size_small")
    # a stated size/number from the fact extractor, so a number is read one way everywhere
    for f in extract_facts(t):
        if f.field == "inquiry_volume_band":
            found.add("inbound_volume_low" if f.value == "under_150" else "inbound_volume_high" if f.value in ("300_1000", "over_1000") else "")
        elif f.field == "crm":
            found.add("crm_present" if f.value == "present" else "crm_absent" if f.value == "absent" else "")
        elif f.field == "company_size" and isinstance(f.value, int):
            found.add("company_size_small" if f.value <= 20 else "enterprise_scale" if f.value >= 1000 else "")
    found.discard("")
    if "crm_absent" in found:
        found.discard("crm_present")
    return tuple(sorted(found))


ALL_LABELS: FrozenSet[str] = frozenset(_RULES) | {"inbound_volume_low", "inbound_volume_high", "crm_present", "crm_absent"}
