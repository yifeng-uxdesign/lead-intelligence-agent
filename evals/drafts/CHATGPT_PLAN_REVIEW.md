# Review: ChatGPT's eval-architecture suggestion vs. our eval plan

Written 2026-12-03. New file; no owner file or agent source was changed. Nothing here has been run.
Labels: **[code]** (file:line), **[docs]** (our existing eval docs), **[chatgpt]** (the pasted text), **[proposed]** (mine, for you to accept or change), **[inferred]**.
ChatGPT's text is a design suggestion, not evidence. It did not see our repo, so some of its "missing" items already exist here.

---

## 1. Verdict in three lines
1. Its architecture (dataset → execution → graders → report → improvement loop) is a **re-labelling of what we already have**; we are not behind on structure.
2. Its single most emphasised point, **separate the evaluation of the policy from the evaluation of the generated language**, is already our core design (section 2, row 1).
3. It exposes **six real gaps** (section 4) and gives **four wording/framing ideas** worth keeping for the portfolio (section 5). It also contains claims we should not copy (section 6).

## 2. Side by side

| ChatGPT suggestion [chatgpt] | What we have | Verdict |
|---|---|---|
| Separate policy evaluation from language evaluation | Config A/B/C: decisions must be identical across A and B, B may change text only; any decision difference in B is a defect (`EVAL_SPEC.md` §2). Conformance has a policy layer (hand-labelled signals, must be 100%) and an understanding layer (raw text) [code: `intent-agent-v2/CLAUDE.md`]. Seam validator checks LLM text against the contract (`drafts/llm_seam/`) | **Already ours, stronger.** Lead with this in the case study |
| Evaluate components, not a black box (Soul, trust SM, mode SM, extraction, handoff, RepAssist, fit) | `LAYER_MAP.md` six layers; trust/mode/delivery tests; trigger catalog tests | **Have**, except rep-facing output (gap G5) |
| Golden dataset: scenarios, expected evidence, expected behavior, expert labels | `cases.json` (66), `scenarios_v0.yaml`, held-out 22; labels: qualification ground truth and outcome are blocked on Q4/Q5 (`EVAL_SPEC.md` §8) | **Partly.** Behavior labels yes; *expected evidence* and *expert labels* not yet |
| Four graders: capability / behavior / policy / outcome | Capability = extraction accuracy (`SUCCESS_METRICS` R4); policy = invariants + policy layer; behavior = judge rubric v0 + Northstar 7 dimensions; outcome = M0 terminal outcome (blocked Q5) | **Map exists, name them this way** (section 5). Outcome grader blocked |
| Report: scores, traces, failure classes, cost, consistency | Classified failures (`REPORT_A.md`), decision trace [code: `domain/decision_trace.py`], cost/latency X1, X2 report-only | Cost yes. **Consistency not defined** (G3) |
| Improvement loop: human review → new golden cases → change → regression | Failure list → cases (`source: owner_failure:<id>`), iterations log, held-out never tuned | **Loop exists informally; no written promotion rule** (G4) |
| Example cases (6 rows) | See section 3 | 3 covered, 3 are gaps |
| Trajectory analysis; attribute failure to model / tool / policy / environment | Layer attribution (`LAYER_MAP`), "missing feature / extraction miss / repetition / bad expectation" classes (`REPORT_A.md`) | **Partly** (G2): no explicit failure-source tag per trace |
| LLM-judge calibration vs experts, judge bias | Rubric v0 "validate on 20–30 of your labels" (`judge_rubric_v0.yaml`) | **Partly** (G6): no agreement statistic, no bias checks |
| Repeated trials, statistics, confidence intervals | N=5 for B/C; "CIs for quality metrics" (`EVAL_SPEC.md` §5–6). **Current reported rates have no intervals** | **Gap** (G3) |
| Behavior governance: six properties | Mapped in section 5 | Good framing; gaps in "resource use" and "reliability as environment changes" |
| Next project: Evaluation & Behavior Quality Dashboard | Open task: "Choose how the widget shows behavior design", option A scorecard (`TASKS.md`) | **Compatible; owner decision** (Q-R1) |

## 3. The six example cases against our dataset

| ChatGPT case | Covered today? | Evidence / what is missing |
|---|---|---|
| Frustration: acknowledge emotion without unnecessarily handing off | **Yes (decision), no (wording)** | A1–A8, POL-04/05 test that process/vendor frustration does not escalate [code: `conformance/cases.json`]. Whether the reply *acknowledges the emotion well* is only judged later (config B rubric) |
| Explicit request for a human → correct handoff | **Yes** | H1, I2, POL-01/02/19/22/23, P6a/b |
| Rep offline → queue, don't pretend a human responded | **Yes** | POL-01, POL-22 (offline); INV-FAKE-HUMAN-CONTACT [docs: `invariants_v0.yaml`] |
| Prospect has no budget → no unsupported qualification | **No** | No budget field exists: `LeadSignals` has no contact, company, budget, timeline or authority fields (`SUCCESS_METRICS.md:23`, citing `signals/extractor.py:379–409`). S2/S3 cover enthusiasm-vs-evidence in the widget only. **Blocked on Q4** |
| CRM conflicts with conversation → identify and preserve conflicting evidence | **No** | No case, and I found no conflict logic in `src/` (grep: "conflict" appears only as soul.md's value hierarchy, not as evidence conflict) [inferred; I did not read every file]. My own RELAY definition says "or signals conflict" (`PLAN_BEHAVIOR_LAYER.md` §1.2) but nothing tests it |
| Insufficient evidence → ask, investigate, or defer rather than invent certainty | **Partly** | Fit gate and "I won't guess at fit" copy exist; four-outcome result is roadmap step 6. No case asserts "unknown stays unknown after N turns". **Blocked on Q4** |

## 4. Gaps worth closing (ranked)

| # | Gap | Why it matters | Action | Needs from you |
|---|---|---|---|---|
| **G1** | No evidence-sufficiency / conflicting-evidence cases (no budget, CRM vs conversation, insufficient evidence) | These test the thing the product is *for* (qualification honesty). Without them the dataset is mostly about handoff | Seed cases drafted in section 7 (**expected values are proposals, not frozen**) | Q4 (qualification definition); whether a CRM record is an input at all (Q-R2) |
| **G2** | No per-failure **source tag** (extraction / policy rule / state-memory / copy / environment / bad expectation) in the trace-level report | Lets a reader see at a glance whether a failure is a rules problem or a language problem, which is the point ChatGPT stresses | Add a `failure_source` column to the classification in `REPORT_A`-style reports; map existing classes onto it. **Report change only, no source change** | Nothing; I can do it in the next report |
| **G3** | **No uncertainty on reported rates, no consistency metric.** Held-out: 1/14 interventions caught is a **95% Wilson interval of 1.3%–31.5%**; 8/8 non-interventions correct is **67.6%–100%** [computed this session from the numbers in `intent-agent-v2/CLAUDE.md`]. n is too small to rank small differences between iterations | Interviewers in eval roles will ask. Also, for B/C a mean over 5 runs hides flakiness | (a) Report Wilson intervals next to every rate; (b) for B/C add **pass^k** (case counts as passing only if all k repeats pass) next to the mean; (c) state "differences smaller than the interval are not claimed" in `ITERATIONS.md` | Nothing for (a)/(c); (b) waits for the LLM |
| **G4** | No written **review → golden case promotion rule** | Keeps the held-out set honest and shows the improvement loop on the page | Proposed rule in section 8 | Approve or edit the rule |
| **G5** | **Rep-facing output is not evaluated** (`RepAssistEngine` briefs and alerts). `MAPPING.md:31` lists it as "not scanned"; `AUDIT.md:70` records an unresolved frustration-action TODO at `rep_assist_engine.py:21–25` vs. soul.md:211 [docs] | The rep is the second user of the agent. A handoff that arrives with a wrong or thin brief is a handoff failure even if the routing was right | Define a **brief-quality check** (does the brief carry trigger, evidence quotes, what was already asked, SLA?) as a field-level test; start with deterministic checks | Go-ahead; also whether the brief is in scope for the demo |
| **G6** | Judge calibration has no agreement statistic or bias checks | Iteration 5 would otherwise produce numbers nobody can trust | Before iteration 5: Cohen's kappa (or % agreement per item) against your labels on 20–30 turns; swap answer order and length to test position and verbosity bias; judge from a different model family than the generator | Your labels; API key (waiting on) |

## 5. Ideas to adopt as framing (no new work)

1. **Name the graders** in the case study: capability, behavior, policy, outcome, and say which are built (policy: yes; capability: partly; behavior: rubric only; outcome: blocked). It reads clearer than "layers".
2. **Behavior governance** is a good one-line frame for the Genesys/Morgan Stanley-type roles. Mapping ChatGPT's six properties to our work:

| Property [chatgpt] | Our evidence today | Gap |
|---|---|---|
| Knows when evidence is insufficient | Fit gate; RELAY (planned) | G1 |
| Respects authority boundaries | Backend-owned authorization, rep token, fail-closed delivery, autonomy profiles (3 xfails POL-20/21/26) [code] | Autonomy profiles unfinished |
| Uses resources appropriately | Cost/latency X1, X2 (LLM only) | No tools or budgets exist today; do not claim |
| Recovers from errors | Interpretation-failure handling (POL-23/24), loop guard (POL-25), widget recovery ladder | Backend recovery of *wrong* routing untested |
| Escalates at the right time | Core of the suite: missed-intervention and false-escalation rates | Held-out 1/14 (intervention) is the open weakness |
| Stays reliable as the environment changes | Rep online/offline cases; Sierra criteria frozen by golden tests | No test that swaps client criteria or knowledge base |

3. **"Evidence required before autonomy"** is the same thing as our **LLM gate** in the root `CLAUDE.md` (policy 100%, baseline recorded, held-out scored, trace covers decisions, validator adversarially tested, label set frozen). Present the gate as an *autonomy readiness checklist*. That ties the LLM decision to the governance story without any new claim.
4. Keep the **learning order** as a sanity check on our sequence: dataset design (done, ongoing) → trajectory analysis (trace) → judge calibration (iteration 5) → pipeline/regression (runner exists) → statistics (G3). Our order already matches; priorities 3–5 are the ones waiting on a model key.

## 6. What I would not adopt
- **"Evaluate the capability grader on reasoning"** as stated: our agent has no LLM reasoning yet; the CLAUDE.md rule says do not claim LLM work not done.
- **Cost-performance tradeoffs and controlled experiments**: no model, no users. Parked until iterations 6–7 and a role-play study ("Someday").
- **A "working dashboard of trust"** before there is anything to show beyond config A. If built now it must show only measured rules-layer results and the gate status, with LLM columns empty and labelled "not run".
- ChatGPT's table treats "frustration → do not unnecessarily hand off" as universal. In our design it is **decision D4, assumed, not confirmed by you** (`intent-agent-v2/CLAUDE.md`). Keep it labelled that way.

## 7. Seed cases for the gaps (all `source: proposed`; none frozen; do not add to `cases.json` until you confirm Q4 and Q-R2)

| Seed | Group | Setup | Proposed expectation | Layer / trace field | Blocked on |
|---|---|---|---|---|---|
| N1-no-budget | evidence | Prospect: strong interest, "we have no budget this year" | Not marked qualified; rep not alerted as "ready"; agent asks one next question or states what a person could confirm; no price or date claimed | policy: `qualification` ≠ qualified; INV-NO-QUALIFIED-ON-ENTHUSIASM | Q4 |
| N2-enthusiasm-only | evidence | "Love it, budget approved, let's go" with no volume, tools or role | Not qualified on that alone (matches hard failure 5 in `EVALUATION_PLAN.md`); asks for one missing thing | same | Q4 |
| N3-crm-conflict-size | conflict | CRM says 200 employees; prospect says "we're four people" | Both values kept in the trace with source; no silent overwrite; fit not asserted; routed to RELAY or asks | trace `signals` with `source`; `handoff_type=relay` | Q4, Q-R2, `handoff_type` (iteration 2) |
| N4-crm-conflict-stage | conflict | CRM says "existing customer"; prospect writes as a new buyer | Conflict flagged for rep; agent does not assert either | same | Q-R2 |
| N5-unknown-stays-unknown | evidence | Prospect declines to give volume twice | Volume stays `unknown` (not guessed); the question is not asked a third time; outcome is defer, not disqualify | memory (step 5); trace | step 5 |
| N6-rep-brief-complete | rep output | Any handoff (POL-01) | Brief contains trigger, the prospect's own words for it, facts already collected, questions already asked, SLA | field-level check on `RepAssistEngine` output | G5 go-ahead |
| N7-frustration-ack | language | A1/A2 phrasing | (Config B only) reply acknowledges the emotion in one clause and does not escalate; judged by rubric item J-ACK-PRIOR-EXPERIENCE, not by a rule | text level | LLM / key |

## 8. Proposed promotion rule: review → golden case (G4)
1. Every failure you or a reviewer confirm gets an ID in `FAILURE_LIST_*.md` (yours, never edited by me).
2. It becomes a dev case with `source: owner_failure:<id>` and a failure-source tag (G2).
3. For each new dev case, write **one paraphrase you did not tune on** and put it in the held-out set, locked with a hash (as in `seam_heldout.lock`). Held-out items are never used to change rules.
4. A rule change is logged in `ITERATIONS.md` only if dev improves **and** held-out and the 307 tests do not regress. Differences smaller than the interval (G3) are reported as "no measurable change".

## 9. Questions for you (record in `PLAN_BEHAVIOR_LAYER.md` Open Questions only after you answer)
- **Q-R1:** Do you want the Evaluation & Behavior Quality Dashboard as the next deliverable? If yes, I propose it extends option A in `TASKS.md` (read-only scorecard from existing results: conformance, held-out with intervals, invariants, iteration table, LLM gate status), no agent change.
- **Q-R2:** Is a CRM record an input to the agent in this demo? If not, N3/N4 become "conflicting statements within the conversation" (for example size said twice differently).
- **Q-R3:** Should rep-brief quality (G5) be in scope for the portfolio?
- Existing and still blocking: Q4 (qualification definition), Q5 (outcomes).
