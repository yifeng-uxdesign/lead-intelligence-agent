# Lead Intelligence Agent (intent-agent-v2) — working notes for Claude Code

Demo for enterpiece B2B sales-qualification agent. Python backend (this repo) + a static JS "Northstar" widget demo (separate repo/folder). Goal: make the deterministic behavior layer correct and *measurable* before adding an LLM, so the demo highlights the behavior-layer design.

## Architecture rule (do not violate)
- **Deterministic Python owns decisions**: trust state, autonomy, handoff, authorization, delivery.
- **LLM (later) only interprets** into a frozen label set, and **phrases** within an approved response contract. A deterministic validator checks outputs.
- Constitution: `src/core/soul.md`. Existing soul-compliance tests must keep passing.

## Current state
- Phase 0 done: target-aware frustration, explicit human requests, offline handoff queuing, ALERT holding copy, RELAY approval (`/rep/approve`), backend-owned authorization (`/chat` takes only lead_id+message; rep endpoints need `X-Rep-Token` / env `LEAD_AGENT_REP_TOKEN`, fail closed 503), loop guard, interpretation-failure handling.
- Delivery matrix (`src/collaboration/delivery_policy.py`): AUTONOMOUS→delivered; ALERT→holding; SHADOW→rep suggestion; RELAY→pending approval; open human intervention overrides to holding; unknown mode fails closed.
- Conformance suite (`conformance/`, `tests/test_conformance.py`): 66 cases, two layers. Policy layer (hand-labeled signals) must reach 100%; understanding layer (raw text) has a recorded baseline the LLM must beat.
- Decision trace (`src/domain/decision_trace.py`): one per turn on `OrchestrationResult.decision_trace`, last 50 persisted in metadata, rep-only via `GET /context` (`decision_trace`). Records signals, every trigger hit (class + evidence), intervention action, rep-notified reason, mode reason, delivery reason, response source, outcome. Iteration 2 added `handoff_type` per turn (`alert` while an intervention is open, else `none`; `relay`/`qualified` are emitted from iteration 3 step 3, see Outcome events) and a session `terminal` record (`GET /context` → `terminal`: `human_handoff_on_trigger` or `none`, `reached_at_turn`, `fallback_count`).
- Conversation memory (iteration 3 step 1): `src/domain/lead_facts.py` + `src/signals/fact_extractor.py`; facts carry value/status/source/turn/evidence, unknown never erases a stated value (R39), conflicts keep history (R40). Rep-only via `GET /context` -> `facts`; trace has `facts_recorded`. Feeds no reply and decides nothing yet. Held-out: `python3 conformance/run_heldout_facts.py` (report-only; 2 known over-extractions left in on purpose).
- Qualification evaluator (iteration 3 step 2): `src/domain/qualification.py`, pure function of facts -> qualified/disqualified/uncertain + next unanswered field; rep-only (`/context` -> `qualification`, trace `qualification_outcome`); reports only, decides nothing. D-5 only from `later`/`no_plan` (vague `none_stated` never disqualifies). D-2/D-3 not observable yet. Held-out: `python3 conformance/run_heldout_qualification.py`.
- Discovery reply selector (iteration 3 step 2b): `src/customer_layer/question_policy.py`, called first in `run_customer_response_path`. Acknowledges, then asks the one next unanswered field (contact only last, see step 4; never a stated/declined/unknown/asked field). Skipped on turn 1, hesitation/objection, decision moment, notice topic, identity question. Trace `response_source` = `agent:ask:<field>`. Copy is draft pending owner approval. Metrics: `python3 conformance/run_heldout_replies.py`. Two tests in `test_phase0_continuity.py` disable it to exercise the loop guard.
- Outcome events (iteration 3 step 3): `src/domain/outcomes.py` + `src/customer_layer/outcome_copy.py` (draft copy). relay (leave intent / ready-to-sign with criteria unmet / unsure after all questions), qualified, disqualified; once each, only in AUTONOMOUS with no human hold; relay stays AUTONOMOUS (not the approval mode). 24-hour promise only in relay copy, clock starts at contact, `GET /rep/overdue`, rep action `followed_up`. Terminals `qualified_handed_to_rep`, `disqualified`; relay is non-terminal. `conformance/scoring.py` exempts exactly the two approved relay time sentences. Held-out: `python3 conformance/run_heldout_outcomes.py` (O-READY miss = narrow `detect_buying_signal`). Step 4: contact is asked last, once, optional (`question_policy.CONTACT_QUESTION`, draft); `POST /session-event` (`idle` -> relay `leave_intent` + outbox message; `close` -> rep task `session_closed`, no customer message; rep-only `/context` -> `session_events`). Widget: `northstar/leave.js` (backend-free unless `WIDGET_CONFIG.leave.backendUrl`). Held-out: `python3 conformance/run_heldout_contact.py`.
- Knowledge router (iteration 4): `src/knowledge/router.py` + `fixture_kb.json` (FIXTURE from the owner's draft KB, not approved). A visitor question (`question_policy.is_visitor_question`) is answered (`agent:kb:<id>`), or marked unverified/miss; the first unverified/miss opens one relay (`kb_miss`, `outcome_copy.kb_miss_copy`), later ones get the short honest line. The selector never asks a discovery question over a visitor question. Held-out: `python3 conformance/run_heldout_questions.py`. `evals/static_audit.py` enumerates the KB texts.
- Conversation repair (iteration 4): `src/customer_layer/repair.py` handles "that's not what I asked" and "straight answer" before the router and selector (tiered, no relay, no discovery question; copy ported from the widget, draft). Known-unknown questions (pricing, security, setup, contracts) get the honest line and the relay in every state. Probes: `python3 conformance/run_interruptions.py`.
- Trigger taxonomy (`TriggerClass` / `TRIGGER_CLASS` / `TRIGGER_PRECEDENCE` in `trigger_catalog.py`): intervention = human_request, frustration (agent/unspecified), commitment_demand, pricing_negotiation, contract_legal_ask → open intervention + hold; attention = strong_buying_signal, pricing_discussion (interest) → rep notified, agent answers; context = competitor, stakeholder → rep notified once per lead (`rep_notices`), agent answers. New intervention detectors are narrow lexical rules in `signal_adapters.py` (replace in step 7).
- Tests: `python3 -m pytest -q` → 372 passed, 2 xfailed (the xfails are the roadmap step-3 gaps: autonomy profiles; POL-26 closed by iteration 1).
- Conformance observer: `human_path` = the customer is offered a person (taxonomy.json), not "rep was notified". The backend observer used to conflate them; fixed in its own commit with baselines recorded before/after (backend false_escalation 0.189→0.038 is measurement only; on a consistent measure, steps 1–2 took it 0.170→0.038).

- Held-out set (`conformance/heldout.json`, `python3 conformance/run_heldout.py`; second set `heldout_iter1.json`, pass its path as an argument): 22 paraphrases of the intervention boundary, report-only, never tune rules to it. Lexical rules today: **1/14 interventions caught (0/12 negotiation/commitment/contract), 8/8 non-interventions correct** — the step-2 detectors are overfit to `cases.json` phrasings. Drafted by the same agent as the rules (not blind); owner should add phrasings. The LLM interpreter (step 7) is judged on this set.

## Workflow for every roadmap step
1. Make the change.
2. Delete the fixed cases from `conformance/known_gaps.json` (strict xfail turns red when a gap starts passing).
3. `./conformance/run_all.sh <path-to-widget-dir> --record` (needs Node; widget dir is `northstar/`), commit the new baselines only if metrics did not regress.
4. Never weaken `cases.json` to make a number pass; changing it changes `cases_hash` and requires re-recording baselines.

## Roadmap (in order)
1. ~~Decision trace (why each turn was held/answered/notified).~~ done
2. ~~Trigger taxonomy~~ done: context / attention / intervention. Closed gaps POL-07, 08, 09, 11, 12, 13, 14. Fixes my Phase 0 regression: holding copy announces a handoff on buying signals before fit is confirmed.
3. Autonomy profiles incl. `restricted` (open gaps POL-20, 21, 26 in `known_gaps.json`, tagged step 3).
4. Response contract + deterministic validator; reuse widget copy as the approved-response library.
5. Conversation memory (facts known, questions asked) — stops re-asking.
6. Phase 1-lite qualification separation: generic fit engine, Sierra criteria frozen by golden tests, per-client signal mapping (`_prospect_signals_from_lead` still maps Sierra keys), four-outcome result, Northstar default in API with empty criteria.
7. LLM interpretation (frozen label set from `conformance/taxonomy.json`), then LLM response generation. Re-measure after each.

**LLM gate**: policy cases 100%, understanding baseline recorded, held-out set scored, trace covers decisions, validator passes adversarial tests, label set frozen.

## Decisions assumed (owner has not explicitly confirmed — ask before changing)
- D1 buying/pricing interest before fit → alert rep, keep fit check, don't hold.
- D2 after a human request → restricted autonomy until a rep resolves.
- D3 approval gate with rep offline → restricted, never unrestricted.
- D4 interventions = human request, agent-directed frustration, commitment/accountability demand, pricing negotiation, contract/legal ask. Competitor/stakeholder = context.
- Open: RELAY with rep offline; SHADOW withholds agent replies (currently implemented as withheld).

- F-d (owner, 2026-12-16): `soul.md` wins. DECISION_READY → COMMITMENT needs a positive buying signal (`trust_state_machine.py`).

## Role-play issues being fixed
1. Agent over-hands-off when the prospect mentions their own team's/vendor's frustration.
2. Agent doesn't recognize when accountability requires a human.
3. Canned "explore or restart" fallbacks; no real understanding of nuance.

## Before any public hosted demo
Durable storage, per-lead locking, restrict CORS (currently "*"), rate limits, session ownership / lead_id spoofing protection.

## Gotchas
- Importing the widget in Node needs a throwaway copy with `package.json {"type":"module"}` (run_all.sh does this).
- Stub extractor failure falls back to the real rule-based extractor by design (POL-23).
- `src/rep_chat (1).py` has a space/paren in its name; rename when convenient.
