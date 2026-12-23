# Soul v2 trace: what the behavior layer must do to reflect it exactly

**Status: soul v2 approved; the behavior changes below are not built.** The target text is `intent-agent-v2/src/core/soul.md` (version 2, approved 2026-12-23; was `soul_v2_DRAFT.md`). "Today" comes from the Phase 0 audit of 2026-12-20 (file:line in the session and in `DESIGN_FRAMING.md` section 5); I did not re-run tests or evals for this file. Any change to agent source needs the owner's go-ahead per iteration (`CLAUDE.md`).

## How "exactly reflect" can be made checkable [proposed]

1. **Every clause has an ID.** Values keep numbers 1 to 10. Conversation rules are CR-1 to CR-8. Guardrail and will-not-do bullets are cited by value and bullet text until the owner wants IDs on them too.
2. **Every behavior rule cites the clause it implements** in its docstring or comment (the compliance tests and validator already do this for values 1, 3, 6, 7).
3. **Every clause has at least one test or eval case.** A small traceability test (proposed) would fail if a clause ID in the soul has no cited test, or a rule cites an ID that no longer exists.
4. **Soul first.** A change to behavior starts as a change to the soul text, then the trace, then the code (the closing note of `soul.md`).
5. **Never edit expected values to make a number pass.** New clauses get new cases; `cases.json` and the eval YAML are not weakened (`CLAUDE.md`).

## Trace of the new and changed clauses

| Clause | What it requires | Today (from the audit) | Behavior files touched | Eval or test needed | Risk to existing evals |
|---|---|---|---|---|---|
| Value 3, turn-taking | Customer can ask any time and is answered; agent's questions judge fit | Question guard and KB router answer visitor questions (`question_policy.py:73-80`); short questions can slip the guard | `question_policy.py`, `knowledge/router.py` | Held-out questions set (exists, 10/10); add short-question cases | Low |
| Value 3, decline | A decline closes only that question; acknowledge and say the agent is there | Discovery fields respect a decline (`ACK_DECLINED`); relay copy re-asks (`outcomes.py:167-168`, `orchestrator.py:763-768`, `outcome_copy.py:14`, `:50-59`); no approved contact-decline line | `outcomes.py`, `outcome_copy.py`, `orchestrator.py` | New: decline then relay does not re-ask (cases for facts with `status=declined`) | Medium: relay copy and held-out outcomes/contact sets |
| Value 8 (answer first, questions improve the answer) | Complete answer within the KB; questions justified; signals as by-product | Fixed question order, rep-field questions (`question_policy.py:33-45`, `qualification.py:31`); state templates ask instead of answer (`behavior_engine.py:120-150`) | `question_policy.py`, `behavior_engine.py`, a way for answers to name the context that sharpens them | New held-out: question chosen by what the answer needs | **High**: replies and qualification held-out sets, the contact test |
| Value 9 (proof not claims) | Approved knowledge only; honest unknowns | KB router with fixture KB; static audit enumerates texts | `knowledge/router.py`, KB content | Existing static audit; add KB-proof coverage once the KB is approved | Low |
| Value 10 / CR-5 (contact gate, recap) | Contact only when something is to be sent or a person wanted; recap first; asked in chat | Contact asked last by list position (`question_policy.py:124-132`); relay, idle and widget ask regardless (`outcomes.py:187-198`, `scenarios.js:206-210`, `:557`, `:584`, `:803`, `:953`, `:982`) | `question_policy.py`, `outcomes.py`, `outcome_copy.py`, `northstar/scenarios.js`, `engine.js` | New: contact asked only after a "send me" or "a person" turn; recap contains only stated facts; contact held-out re-labelled | **High**: `test_asks_one_unanswered_field_once_and_contact_last_exactly_once`, contact held-out (14/14) |
| Value 10 / will-not-do (leaving is good) | No-contact exit is not a failure; exits may be counted anonymously | No terminal outcome for "answered and left" (`session_state.py:244-262`); metrics and M8 need contact (`PLAN_BEHAVIOR_LAYER.md:83`, `PLAN_PORTFOLIO_DEMO.md:15-26`); `qualification.py:46` requires contact for `qualified` | `session_state.py`, `outcomes.py`, eval docs | New terminal outcome (owner decision); metric for good exit | **High**: terminal records, conformance baselines |
| CR-1 (opening, three topics) | Intro, ask what to help with, three topics from the KB | AWARENESS reply asks what brought them in (`behavior_engine.py:211`); selector skips turn 1 (`question_policy.py:140`) | `behavior_engine.py`, `question_policy.py` | New: opening test; topics must all be answerable by the KB | Medium; waits for the KB review (`evals/drafts/KB_REVIEW.md`) |
| CR-2 (context questions) | Ask for context the answer needs; record the fact | Does not exist | New logic | New held-out | Medium |
| CR-3 (target fields) | After an answer, ask one unengaged field; contact excluded | `next_field_to_ask` exists (`qualification.py:114-129`); order differs | `qualification.py`, `question_policy.py` | New | Medium |
| CR-4 (one prompt per topic) | Never repeat a topic | Selector never re-asks a field; widget re-offers contact | selector OK; widget tiers | Existing loop-guard tests; add widget cases | Low |
| CR-6 (pacing) | One ask turn per two turns; no asks in a hold | Hold respects "no asks" in code paths; no pacing counter | `orchestrator.py`, `question_policy.py` | New | Medium |
| CR-7 (question gate) | Question must improve the answer or judge fit | Not enforced | selector | New | Medium |
| CR-8 (offer a person) | Two cases; for a direct request, say contact is best | Q-P2b open: "Let me talk to someone" does not ask how to reach them; R42 forbids asks during a hold | `holding_responses.py`, `outcome_copy.py` | New | Medium; owner decided R42 stands, so the recap must not ask during a hold |
| AWARENESS row | Brief introduction and three topics | Same as CR-1 | `behavior_engine.py` | Same | Same |
| Docs that restate rules | Must agree with the merged soul | `CONVERSATION_DESIGN.md` R18/R36, `PLAN_BEHAVIOR_LAYER.md` M8, `DESIGN_FRAMING.md` | docs only | n/a | n/a |

## Suggested order [proposed]

1. Approve the soul text (or edit the draft), then replace `soul.md`.
2. Add clause citations and the traceability test (no behavior change).
3. Decline fix in relay copy and the idle message (smallest, clearest gap).
4. Contact gate with recap, and removal of contact buttons.
5. Terminal outcome and metrics for "answered and left".
6. Opening (CR-1) after the KB review; then context questions (CR-2) and target fields (CR-3) with pacing (CR-6).

Each step is one iteration: baselines recorded before and after, held-out cases written first, and expected values never loosened.

## Not decided here

- Whether the rep-field questions (budget, who decides, decision process) are asked only when the visitor raises them.
- The decline copy and the recap wording (customer text needs owner approval).
- Whether the widget (scripted, no backend) must follow the same rules as the backend.
