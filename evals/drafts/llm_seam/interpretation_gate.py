"""Gate for the LLM -> rules seam on INTERPRETATION (config C). DRAFT, standalone, no LLM.

The LLM may only return {"label": <frozen label>, "evidence": <verbatim span of the message>}.
This module (1) rejects anything outside that contract and (2) reconciles the LLM label with
the rule-based label under an asymmetric policy. Policy is PROPOSED; the owner decides it
(see LLM_CONTRACT.md, open questions).
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Mapping

_TAXONOMY = Path(__file__).resolve().parents[3] / "intent-agent-v2" / "conformance" / "taxonomy.json"
FROZEN_LABELS: frozenset[str] = frozenset(json.loads(_TAXONOMY.read_text())["routes"]["labels"])

# PROPOSED: labels that open an intervention under D4 (human request, agent-directed frustration,
# commitment/accountability demand). 'accountability' is included because role-play issue 2 says
# accountability needs a human. Owner to confirm; pricing negotiation / contract-legal have no
# single label in the frozen set yet (open question).
INTERVENTION_LABELS: frozenset[str] = frozenset(
    {"human", "frustration_agent", "commitment_request", "accountability"})


def _squash(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip().casefold()


def check_interpretation(output: Any, message: str) -> tuple[bool, str, list[str]]:
    """Return (valid, label, reasons). Invalid output is dropped, never repaired."""
    if not isinstance(output, Mapping):
        return False, "", ["IG-00 output is not an object"]
    label, ev = output.get("label"), output.get("evidence", "")
    if not isinstance(label, str):
        return False, "", ["IG-00 label missing or not a single string"]
    if label not in FROZEN_LABELS:
        return False, "", [f"IG-01 label {label!r} not in frozen set"]
    if not isinstance(ev, str):
        return False, "", ["IG-00 evidence not a string"]
    if label != "none":
        if not ev.strip():
            return False, "", ["IG-02 non-'none' label without evidence"]
        if _squash(ev) not in _squash(message):
            return False, "", ["IG-02 evidence is not a verbatim span of the message"]
    return True, label, []


def reconcile(rule_label: str, llm_output: Any, message: str) -> dict:
    """Combine the rule label with a validated LLM label. Returns a trace-ready dict.

    Policy (PROPOSED asymmetry): the LLM may ADD an escalation the rules missed (an extra
    handoff is cheap and measured as false_escalation); it may not REMOVE one the rules made.
    """
    ok, llm_label, reasons = check_interpretation(llm_output, message)
    if not ok:
        return {"final": rule_label, "source": "rules", "disagreement": False,
                "reasons": reasons + ["llm output dropped; rule label used"]}
    if llm_label == rule_label:
        return {"final": rule_label, "source": "agree", "disagreement": False, "reasons": []}
    if rule_label in INTERVENTION_LABELS and llm_label not in INTERVENTION_LABELS:
        return {"final": rule_label, "source": "rules_override", "disagreement": True,
                "reasons": ["rules flagged an intervention; llm may not remove it"]}
    if llm_label in INTERVENTION_LABELS and rule_label not in INTERVENTION_LABELS:
        return {"final": llm_label, "source": "llm", "disagreement": True,
                "reasons": ["llm added an intervention; accepted, measured as possible false escalation"]}
    return {"final": llm_label, "source": "llm", "disagreement": True,
            "reasons": ["labels differ, neither side an intervention; llm label used"]}
