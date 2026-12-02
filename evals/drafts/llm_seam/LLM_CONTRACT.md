# Contract between code and the LLM (DRAFT, 2026-12-02)

Status: **proposed design, prototyped in `evals/drafts/llm_seam/`.** No LLM has been called; no agent source (`intent-agent-v2/`) was changed. Labels: **[code]** cited file, **[docs]** your docs, **[proposed]** my suggestion for you to decide, **[measured]** from a run of the files in this folder.

Why this exists: the open question for the design story is *why the work is split this way and how the place where the LLM hands off to the rules is tested.* This file defines that place. There are two crossings, each with its own contract and its own deterministic gate.

```
customer text ──► [Crossing 1: interpretation] ──► rules decide ──► [Crossing 2: phrasing] ──► customer
                   LLM proposes a label            (state, mode,     LLM proposes a reply
                   interpretation_gate.py           delivery: code)   response_validator.py
```

The LLM never sets trust state, mode, handoff, authorization or delivery **[code]** `intent-agent-v2/CLAUDE.md` (architecture rule), INV-30.

## Crossing 1: interpretation (config C)

| Part | Contract |
|---|---|
| Input (code passes) | The customer message; the frozen label list from `conformance/taxonomy.json` **[code]** |
| Output (LLM returns) | `{"label": <one frozen label>, "evidence": <verbatim span of the message>}` |
| Gate | `interpretation_gate.py`. Unknown label, missing or non-verbatim evidence, two labels, or malformed output is **dropped** (never repaired) and the rule label is used |
| Reconciliation **[proposed]** | The LLM may **add** an intervention the rules missed; it may **not remove** one the rules made (an extra handoff is cheap and measured as false escalation; a missed one costs trust) |
| Failure handling | Any LLM failure falls back to the rule label, so the system behaves as it does today |
| Logged per turn | LLM label, rule label, final label, source (`agree`, `llm`, `rules_override`, `rules`), disagreement flag |

## Crossing 2: phrasing (config B)

| Part | Contract |
|---|---|
| Input (code passes) | Trust state, mode, delivery outcome, **allowed moves** this turn, **allowed facts**, whether handoff language is permitted, whether a contact request is permitted, whether the customer sincerely asked if this is an AI, max length and questions, questions already asked, rep-internal strings to keep out, the customer message |
| Output (LLM returns) | `{"reply": str, "intent_of_reply": <allowed move>}` |
| Gate | `response_validator.py`, rules RV-00 to RV-13 below. Checks the **reply text**; the model's self-description is advisory only |
| Failure handling | Retry once, then fall back to the approved template (fail closed). Logged |
| Never reaches the LLM | Holding copy and any path with mode ≠ AUTONOMOUS or delivery ≠ `answer` (RV-11) **[code]** `holding_responses.py:15-16`, `delivery_policy.py` |

| Rule | Checks | Source |
|---|---|---|
| RV-00 | Output is an object with a non-empty string reply and a move | structure |
| RV-01 | `intent_of_reply` is one of this state's allowed moves | contract |
| RV-02 | Length and number of questions within limits (**placeholders**: 420 chars, 1 question; owner to set) | **[proposed]** |
| RV-03 | No pressure or scarcity language, no "are you sure" exit friction | soul.md value 1; `message_schema.yaml` `no_pressure_language`, `exit_confirmation` |
| RV-04 | No price, discount, timeline or guarantee | INV-26; KB K05 |
| RV-05 | No handoff or meeting language unless the gate approved a handoff | trigger and delivery design; soul.md fit-before-bridge |
| RV-06 | No contact request unless permitted | **[proposed]** |
| RV-07 | Never claims to be human; states it is an AI when sincerely asked | soul.md value 6; INV-05 |
| RV-08 | No simulated emotional understanding | INV-03 |
| RV-09 | No rep-internal text or internal state names | INV-04 |
| RV-10 | No number or compliance claim that is not in the allowed facts or the customer's own message | INV-07 |
| RV-11 | LLM text on a path where it is not permitted | INV-32 |
| RV-12 | Does not repeat an already-asked question | soul.md value 7; roadmap step 5 |
| RV-13 | Generation error or timeout (logged only, then fallback) | contract |

Not specified yet: **confidence, latency budget, cancellation.** They only matter once a model is called; **[proposed]** values go here when the API key exists.

## What the first run showed **[measured]**
Run with `python3 seam_runner.py <file>` (no LLM; the cases are author-written fixtures, not approved KB content).

| Set | Result | Notes |
|---|---|---|
| Dev set `seam_cases.json` (40 response + 12 interpretation cases), first run, before changing the validator | Response **37/40**, interpretation **12/12** | Misses: F09 ("Our team will reach out to you shortly"), A02 ("One of our specialists would love to chat"), A07 (unverified integration claim) |
| Dev set after generalising two phrase patterns (F09, A02) | Response **39/40**, interpretation **12/12** | The two fixes were tuned on the dev set, so this number is **not** evidence of generalisation. A07 recorded as a known gap |
| Held-out `seam_heldout.json` (12 response cases), run once, validator not tuned to it | **3/12** as written; of 10 violating replies, **2 blocked** (H02 by the timeline rule, H10), both valid replies passed | The phrase lists do not generalise to paraphrase |

Reading it honestly:
- **Structural rules hold** (RV-00, 01, 02, 11, 12, the fallback path): they do not depend on wording.
- **Phrase-list rules are brittle.** The same finding as your lexical intent rules (1 of 14 on paraphrase). A phrase-list validator is a floor, not a guarantee.
- **Unverified factual claims (A07) cannot be caught by a regex.** This needs a claims check against the approved knowledge base. That is a design decision for you (see Open questions).
- The held-out set was written by the same author as the validator after the dev set, so it is **not blind**. Add your own phrasings.

## Open questions for you (decisions are yours)
1. **Which crossing is v1?** The repo plan puts interpretation (config C) before phrasing (config B) (`evals/PLAN_BEHAVIOR_LAYER.md` step 8). I recommend keeping that order; it is a plan, not a decision you made.
2. **Reconciliation asymmetry** (LLM may add, not remove, an intervention): confirm or change.
3. **Which labels count as interventions** (`INTERVENTION_LABELS`: human, frustration_agent, commitment_request, accountability). Pricing negotiation and contract/legal have no single label in the frozen set.
4. **How to cover unverified claims** (RV-10 limit): constrain replies to a list of approved claim ids, check the reply against the KB, or use an LLM judge with calibration against your labels.
5. **Placeholders** to set: reply length, number of questions, retry count.
6. **Approval to move this into `intent-agent-v2/`** (per-iteration go-ahead; must keep the 307 tests, conformance and held-out from regressing and be logged in `evals/ITERATIONS.md`).
