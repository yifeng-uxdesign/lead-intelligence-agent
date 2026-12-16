"""Qualification evaluator: qualified, disqualified or uncertain, from remembered facts.

Iteration 3, step 2. Criteria are the owner's (``evals/drafts/QUALIFICATION_CRITERIA.md``,
``evals/PLAN_BEHAVIOR_LAYER.md`` 6.1):

- ``qualified`` needs Q-1 contact, Q-2 ICP fit, Q-4 timeline within 6 months, Q-5 who decides,
  plus budget and decision process. The scorecard (Q-3) is not used. Security/compliance is
  record-only. There is no turn or question limit.
- ``disqualified`` only on a clear, explicit statement: D-1 region outside EMEA/Americas,
  D-5 no budget, a stated date beyond 6 months, or an explicit "no plan to buy" (timeline
  ``later`` / ``no_plan``). Vague browsing ("just looking", "no rush") is ``none_stated`` and never disqualifies. D-2 (invalid contact) and D-3 (no authority and
  no path) are not observable with today's extractor, so they are never emitted here. D-4
  (active customer) lives in the team's CRM; a scenario may set ``fixture_active_customer``.
- R39: unknown is not "no". A declined or unknown answer never disqualifies and never
  counts as met.

Pure function of the facts. It decides nothing by itself: this step only reports. It does
not change trust state, mode, handoff or any customer reply.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from src.domain.lead_facts import STATUS_STATED, is_answered, stated_value

QUALIFIED, DISQUALIFIED, UNCERTAIN = "qualified", "disqualified", "uncertain"
KEY_FIXTURE_ACTIVE_CUSTOMER = "fixture_active_customer"

# Order a person would ask in: lightest and most relevant first, contact last.
ASK_ORDER = ("crm", "inquiry_volume_band", "timeline", "budget", "who_decides", "decision_process", "contact")


def _contact_met(m: Dict[str, Any]) -> bool:
    return bool(stated_value(m, "contact_email") or stated_value(m, "contact_phone"))


def _contact_answered(m: Dict[str, Any]) -> bool:
    return is_answered(m, "contact_email") or is_answered(m, "contact_phone")


def _criteria(m: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
    crm = stated_value(m, "crm")
    load = stated_value(m, "inquiry_volume_band") or stated_value(m, "company_size")
    return {
        "Q-1 contact": {"field": "contact", "met": _contact_met(m), "answered": _contact_answered(m)},
        "Q-2 crm": {"field": "crm", "met": crm == "present", "answered": is_answered(m, "crm"),
                    "negative": crm == "absent"},
        "Q-2 load": {"field": "inquiry_volume_band", "met": load is not None,
                     "answered": is_answered(m, "inquiry_volume_band") or is_answered(m, "company_size")},
        "Q-4 timeline": {"field": "timeline", "met": stated_value(m, "timeline") == "within_6_months",
                         "answered": is_answered(m, "timeline")},
        "Q-5 who decides": {"field": "who_decides", "met": stated_value(m, "who_decides") in ("self", "other"),
                            "answered": is_answered(m, "who_decides")},
        "budget": {"field": "budget", "met": stated_value(m, "budget") == "has_budget",
                   "answered": is_answered(m, "budget")},
        "decision process": {"field": "decision_process", "met": stated_value(m, "decision_process") == "stated",
                             "answered": is_answered(m, "decision_process")},
    }


def _disqualifiers(m: Dict[str, Any]) -> List[Dict[str, Any]]:
    out: List[Dict[str, Any]] = []

    def ev(field: str) -> Dict[str, Any]:
        e = m.get("facts", {}).get(field, {})
        return {"field": field, "value": e.get("value"), "turn": e.get("turn"), "evidence": e.get("evidence")}

    if stated_value(m, "region_group") == "other":
        out.append({"id": "D-1", "reason": "region outside EMEA and the Americas", **ev("region_group")})
    if stated_value(m, "budget") == "no_budget":
        out.append({"id": "D-5", "reason": "stated no budget", **ev("budget")})
    if stated_value(m, "timeline") in ("later", "no_plan"):
        out.append({"id": "D-5", "reason": "stated no plan within 6 months", **ev("timeline")})
    if m.get(KEY_FIXTURE_ACTIVE_CUSTOMER):
        out.append({"id": "D-4", "reason": "active customer (scenario fixture)", "field": None,
                    "value": True, "turn": None, "evidence": "fixture"})
    return out


def evaluate_qualification(metadata: Dict[str, Any]) -> Dict[str, Any]:
    crit = _criteria(metadata)
    dq = _disqualifiers(metadata)
    met = [k for k, v in crit.items() if v["met"]]
    unmet = [k for k, v in crit.items() if not v["met"]]
    blocking = [k for k, v in crit.items() if v.get("negative")]
    if dq:
        outcome, reason = DISQUALIFIED, "clear disqualifier stated"
    elif not unmet:
        outcome, reason = QUALIFIED, "all required criteria met"
    else:
        outcome = UNCERTAIN
        reason = ("a criterion is stated as not met; a person decides" if blocking
                  else "required criteria still missing or unanswered")
    return {
        "outcome": outcome,
        "reason": reason,
        "met": met,
        "unmet": unmet,
        "blocking": blocking,
        "disqualifiers": dq,
        "next_field": next_field_to_ask(metadata),
    }


def next_field_to_ask(metadata: Dict[str, Any]) -> Optional[str]:
    """The next field nobody has answered yet (stated, declined and unknown all close a question)."""
    answered = {
        "crm": is_answered(metadata, "crm"),
        "inquiry_volume_band": is_answered(metadata, "inquiry_volume_band") or is_answered(metadata, "company_size"),
        "timeline": is_answered(metadata, "timeline"),
        "budget": is_answered(metadata, "budget"),
        "who_decides": is_answered(metadata, "who_decides"),
        "decision_process": is_answered(metadata, "decision_process"),
        "contact": _contact_answered(metadata),
    }
    for f in ASK_ORDER:
        if not answered[f]:
            return f
    return None
