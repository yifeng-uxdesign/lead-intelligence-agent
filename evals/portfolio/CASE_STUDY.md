# Case study: designing and evaluating the behavior of a lead-qualification agent

**Status: living draft v0.1 (2026-11-23).** Written from the project record in this repository. Voice is first person so you can edit it directly; anything I cannot know is marked **[your input]**. Claims are tied to files so you can verify them. Update this document at every milestone (rule in `/CLAUDE.md`); the Update log at the end records each change.

Labels: **record** = documented in this repo (file cited); **measured** = from an eval run; **planned** = not done yet. Nothing marked planned should be presented as done.

---

## 1. One-line pitch
I designed the decision rules of a customer-facing conversational agent (when to answer, when to say "a person will answer", when to hand a lead to a rep, and how), then built an eval harness that measures those rules and used its failures to decide what to build next.

**Three versions of the opening line, by target role** (use one):
- *UX / conversation-design leadership (Genesys-type):* "I define when AI hands a customer to a person, with what context and what honesty, as a framework teams can reuse."
- *Prompt and agent-systems (1mind-type):* "I design the routing and contracts around an LLM agent: when it answers, asks, escalates or declines, and how each decision is tested."
- *Evaluation-heavy (Morgan Stanley-type):* "I build the evaluation method for conversational AI behavior: invariants, classified failures, groundedness checks and a judge calibrated against human labels."

## 2. Project background
- **What it is (record):** Northstar's lead-qualification agent. A B2B website visitor talks to an AI assistant; the system decides whether to keep conversing, answer from approved knowledge, alert a person, ask a rep to decide, or hand a qualified lead to an account executive. Three parts: a scripted demo widget (`northstar/`), a Python behavior backend (`intent-agent-v2/`) and a rep/lead workspace (`rep-workspace/` on `main`, plus a stand-in `northstar/workspace.html`).
- **Why it exists (record, `intent-agent-v2/CLAUDE.md`):** make the *deterministic behavior layer correct and measurable before adding an LLM*, so the project shows behavior-layer design, not model magic. Architecture rule: deterministic code owns decisions (trust state, handoff, authorization, delivery); an LLM may only interpret into a frozen label set and phrase within an approved contract, checked by a validator.
- **The product problem (record, `PLANNING_LOG.md`, "Intelligent Intake & Decision Routing"):** inbound inquiries are slow and inconsistent to triage; reps lose time on unqualified leads; fast, honest first conversations matter. Target customer and ICP: `northstar/ICP_DRAFT.md` (marketing and revenue leaders, smaller teams with heavy inbound, EMEA and the Americas; draft, with decisions marked).
- **Starting point (measured, `northstar/EVALUATION_PLAN.md`, 2026-11-14):** the demo widget failed or partly failed 5 of 6 test scenarios; in four interruption tests, 24 of 24 replies were the same canned fallback.

## 3. The product problem and the design problem
**Product problem (the business's; section 2).** Inbound leads are answered slowly and inconsistently, reps spend time on leads that are not ready, and an AI that talks to prospects can damage trust if it over-claims or mishandles a human request. It is judged by business outcomes: how fast the right person reaches a ready lead, how many handed-off leads reps accept, how much rep time is saved, and what risk the AI adds.
**Design problem (mine).** The business wants those outcomes; the design question is what the agent should *decide and say* in each situation so that they become likely, and so that I can test the answer before launch:

> How should an AI first-contact agent behave so that a visitor is helped honestly and a rep receives the right lead at the right time?

The difference in one line: the product problem says *what must improve for the business*; the design problem says *which behaviors (rules, flows, copy) I control that could make it improve, and how I will know before launch*. Business metrics are the outcomes, design levers are my work, and leading indicators (measurable in evals) bridge them. Section 3b sets this out.

Sub-problems I framed (record, evolving through the logs):
1. **Handoff:** not one thing. Three kinds with different customer experience and rep action: **alert** (a human is needed), **relay** (the agent cannot tell if the lead qualifies, a rep decides), **qualified** (hand to the AE). Decided 2026-11-22 (`evals/PLAN_BEHAVIOR_LAYER.md`).
2. **Honesty at the edge of knowledge:** security, compliance, pricing and accountability questions must not be answered with invented claims. Rule: retrieve an approved answer first; if none, say a person will answer and alert.
3. **Qualification without pressure:** what counts as qualified, and what the agent may ask, in what order, without re-asking (`evals/drafts/QUALIFICATION_CRITERIA.md`).
4. **Recovery and turn-taking:** interruptions, repeats, "that's not what I asked" (`northstar/CONVERSATION_DESIGN.md`).
5. **Measurability:** every rule should be checkable, so a change can be shown to help or harm.

## 3b. Business value: the metrics the design is meant to move
How I state value without over-claiming. Three tiers: **measured now** (proxies from my evals, config A), **hypothesis with a measurement plan** (needs real traffic), **not claimed** (revenue lift, conversion, ROI: no production data exists, and the ICP evidence for response speed is vendor-authored; `northstar/ICP_DRAFT.md` §2.1 says not to present it as a result Northstar delivers).

| Business outcome | Design lever | Leading indicator (measured in evals) | Baseline today (measured) | Production measure (hypothesis, not measured) |
|---|---|---|---|---|
| **A person reaches a ready or asking lead fast** (speed to the right human) | Alert path, trigger rules, holding copy, response times per trigger | Missed-intervention rate; human request recognized | "Let me talk to someone" recognized 0 of 6 runs (`REPORT_A.md`); held-out interventions missed 13 of 14 (`IMPACT_ANALYSIS.md`); conformance missed-intervention backend 0.0, widget 0.111 (`evals/widget/conformance-2026-12-01.md`) | Time from first message to a person's first reply when a human is needed; share answered within the response target (`trigger_catalog.py` SLAs: 15 to 120 minutes) |
| **Reps get leads worth their time** (qualified yield, less rep time on unready leads) | Qualification evaluator, question policy, memory, relay | Qualification precision and recall against my blind labels; unneeded-handoff rate | **Not measurable yet:** no qualification state exists, so 0 sessions can reach a qualified handoff (feature missing) | Rep acceptance rate of handed-off leads; leads to meetings booked; rep minutes per handed-off lead (long-term outcome measures; not used in evals by my decision) |
| **No harm to trust or the brand** (no invented claims, no wrongful escalation) | Invariants, knowledge-first answering, fail-closed delivery | Invariant violations; unsupported-claim rate; false-escalation rate | 0 violations in 82 runtime checks per mode and 0 in 59 templates; unsupported claims 0; false escalation backend 0.038, widget 0.137 | Complaints or escalations traced to a wrong answer; compliance review outcomes |
| **Conversations that do not dead-end** (customer experience) | Recovery rules, router, question policy | Canned loop-breaker turns; repeated replies; fallback rate | Loop-breakers on 4 of 5 turns in GD-S3, 2 turns each in S1, S4, S5 (`IMPACT_ANALYSIS.md` §5); widget fallback behavior in `evals/widget/` | Abandonment and completion rate; satisfaction; handoff-quality feedback from reps |

**How I would word it in the portfolio (template; fill the bracketed numbers only after the iteration runs):**
- *Baseline:* "My first eval run showed the agent did not recognise a human request phrased as 'Let me talk to someone' in any of six scenarios, so a visitor asking for a person would have been answered by the bot."
- *After a change:* "After iteration 1 the same check passes in [x of 6] scenarios; the held-out phrasing set moved from [a] to [b]; business meaning: [fewer asks for a person left unrouted]."
- *Claim boundary:* "I did not measure pipeline or conversion; this is a design and evaluation study, and the production metrics above are the measurement plan."

**Emphasis by audience (inferred from the postings):** design leadership cares about trust, task completion and the quality of the handoff; product leadership about qualified yield, rep time and risk; engineering and evaluation roles about reliability, safety and measurability. Each row of the table serves one of these.

## 4. My role and decisions
**[your input: confirm wording and add prior experience.]** I owned problem framing, product and design decisions, test judgments and the plan; I used Claude Code as an implementation and analysis partner for code, test harnesses and drafts, and reviewed what it produced. Evidence of my decisions (record, `PLANNING_LOG.md` and `evals/PLAN_*`):
- Defined the ICP boundaries and disqualifiers; decided that an explicit "no budget or no plan within 6 months" **disqualifies**, while "unknown" does not; chose supported regions; accepted a placeholder lead-score bar.
- Defined handoff as alert and relay (relay = qualification uncertain), with the qualified handoff to an AE as the ultimate goal (2026-11-22).
- Chose knowledge-first answering with alert on a miss.
- Ran two manual test rounds on the widget and reported failures (F1–F9): pacing, narration lines, suggested replies, prototype wording in the handoff, ignored interruptions, irrelevant answers.
- Decided to drop demo scenarios that do not reflect real situations; chose persona-driven demos with the lead workspace shown beside the chat.
- Decided rules come first, a small LLM prototype later, and an LLM-as-judge exhibit.
- Defined success: a session passes when it reaches the correct terminal outcome (qualified handoff, disqualified, handoff, or informational) with no invariant violation and no unneeded handoff.

## 5. The solution (current state)
**Architecture (record):** pipeline per turn: extract signals → trust state → trigger evaluation → mode transition → delivery authorization → reply from approved templates or holding copy → decision trace (`intent-agent-v2/src/orchestrator.py`). Layer map and where an LLM may go: `evals/drafts/LAYER_MAP.md`.
**Behavior rules (record):** value constitution (`intent-agent-v2/src/core/soul.md`, seven values), trigger catalog with three classes (context, attention, intervention) and fixed precedence (`src/domain/trigger_catalog.py`), delivery matrix that fails closed (`src/collaboration/delivery_policy.py`), approved holding copy (`src/customer_layer/holding_responses.py`).
**Handoff framework (planned design, `evals/PLAN_BEHAVIOR_LAYER.md`):** three handoff types, knowledge router, qualification evaluator. Visualised on the design canvas, board 2.
**What is built vs planned (be explicit in the portfolio):**
| Built (record) | Planned |
|---|---|
| Alert path with holding copy, trigger catalog, trust and mode machines, decision trace, 337 tests (335 pass, 2 known-gap xfail), 66-case conformance suite, widget with recovery, pacing and question-first answering, workspace stand-in | Relay and qualified handoff, memory, qualification evaluator, knowledge router, contact capture, LLM extraction and phrasing, wired workspace |

## 5b. Trust: how the agent earns it
**Added 2026-12-09 (owner direction). Status: draft; full detail in `evals/portfolio/TRUST_MAP.md`, visual on canvas board 16.**
- **The reframe.** I built a trust state machine to "build trust". Reading the code showed it models the visitor's *mindset stage* (awareness to commitment) and picks the agent's posture, and its trust score is sentiment mapped to three values (0.82, 0.55, 0.28) **(code: `trust_state_machine.py`, `signal_adapters.py:72-81`)**. It cannot show earned trust. So the state machine stays as a **posture selector**, and trust is earned by six behaviors, each with a rule, an invariant, an eval and a status.
- **Six behaviors** (ability, integrity, benevolence, per Mayer, Davis and Schoorman 1995, plus three a lead agent needs): useful and correct answers that remember; honesty about what it is and does not know; respect for pace and refusal; a person at grey areas; follow-through; recovery.

| Behavior | Status | Key evidence |
|---|---|---|
| Useful, correct, remembers | Not built | 117 of 146 baseline failed checks were missing features (measured) |
| Honest | Built for templates; untested under an LLM | 0 violations in 82 runtime checks per mode and 63 templates; validator blocked 2 of 10 violating held-out replies (measured) |
| Respects pace and "no" | Partial | Widget baseline 2026-11-15: 0 of 8 accepted a refused email; not re-scored |
| A person at grey areas | Partial | Original held-out 1 of 14 interventions caught; new set 4/17 to 14/17 after iteration 1 (measured) |
| Follows through | Not built | No real response time exists |
| Recovers | Partial | 5 widget scenarios still failing after step 2; not re-scored |

- **Decision (owner, 2026-12-09):** add a **separate record of trust signals** (what visitors do after the agent acts), observation only, no score, never a decision input (`evals/drafts/TRUST_SIGNALS.md`; **spec only, not built**). It is meaningful only on real or role-played conversations, so no trust result is claimed from scripted runs.
- **Order of work by trust impact (owner agreed):** grey-area recognition, approved knowledge and router, memory, follow-through; each source-changing iteration needs the owner's go-ahead.
- **Claim boundary:** this shows how trust is designed for and tested, not that visitors trust the agent.

## 6. Process: iterations and evals
**Phase 1: conversation quality in the widget (2026-11-12 to 17, record `PLANNING_LOG.md`).** Wrote a conversation design (`northstar/CONVERSATION_DESIGN.md`: rules R1–R50, plain-language word list), built a recovery ladder, repair intents, question-first answering, turn queue and bubble-by-bubble pacing, a demo knowledge base and a provisional lead workspace. Two owner test rounds exposed failures (F1–F9, `northstar/FAILURE_LIST.md`); I fixed pacing, removed agent-narration lines, added question handling and removed "prototype" wording.
**Phase 2: define "good" (2026-11-14 to 16).** ICP research and decisions (`northstar/ICP_DRAFT.md`), accept criteria, six test scenarios plus two approved additions, a seven-dimension rubric with six hard failures (`northstar/EVALUATION_PLAN.md`).
**Phase 3: audit the behavior layer (2026-11-18, `evals/drafts/`).** Mapped what exists against what a complete eval needs (spec, metrics, taxonomy, dataset, rubric, trace, invariants); found contradictions between docs and code (for example the trust machine allows COMMITMENT without a buying signal while `soul.md` forbids it); wrote success metrics, 24 candidate invariants, a failure taxonomy limited to my own reported failures, a trace schema and a layer map.
**Phase 4: first eval run, config A (2026-11-19, `evals/REPORT_A.md`).** Mapped scenario placeholders to the real code, built an adapter, a runner (free-text and structured modes, which separate extraction misses from logic bugs), a static audit of the template bank and a classified report. **Measured:** 146 failed checks: 117 missing feature, 18 extraction miss, 7 repetition, 4 bad expectation; 0 invariant violations in 82 checks per mode and 0 hits in 59 templates; "Let me talk to someone" was never recognized in 6 of 6 runs. The result was not "tests failing": it was a map of what to build.
**Phase 5: decisions and plans (2026-11-22 to 23).** Rethought handoff (alert, relay, qualified), knowledge-first rule, missing-feature backlog ranked by evidence, persona-driven demo plan, job-requirements consolidation (`evals/PLAN_*`, `JD_*`).
**Impact analysis before iteration 1 (2026-12-01, `evals/IMPACT_ANALYSIS.md`).** Before changing any source I attributed each of the 146 failed checks to its primary blocker and simulated the three planned rule fixes with runtime patches (no source change). **Measured/simulated:** rule fixes reach 15 of 146 (10%); missing features account for 103 (71%), open decisions 24 (16%). One simulated fix exposed a coincidental pass (a keyword that happened to match), and the held-out guard turned out to be blind to the planned fixes, so iteration 1 needs new held-out items. Decision made: treat iteration 1 as a safety and honest-measurement step, not a pass-rate step.
**Iteration 1: rule fixes (2026-12-02, `evals/ITERATIONS.md`).** Wrote a new held-out set first (17 phrasings, kept in its own file so I could not tune to it), then fixed human-request phrases, the "budget" and "approved" false alarms, and added approved variants of the follow-up holding copy. **Measured:** failed checks 146 → 132 (14 flips, no pass turned to fail); new held-out set 4/17 → 14/17; 323 tests pass; the conformance understanding metrics are identical to the baseline; the original held-out set is unchanged at 9/22 because negotiation, commitment and contract phrasing was out of scope. Two honest findings: the competitor fix (HubSpot) was held back because removing the false alarm exposed a case that had passed only through that coincidence (a reply selector is needed), and my own audit missed the new approved copy until I made it enumerate all variants.
**Plan change (2026-12-15, owner): complete the rules and missing features before any prompt or LLM work.** Reason from the discussion: config B needs allowed moves, approved facts and memory to have anything decided to phrase; config C needs the signal fields and settled label definitions; an LLM judge of trust state or qualification needs the criteria and tests the missing features define. Prompt v1 core (`evals/drafts/llm_seam/SYSTEM_PROMPT_V1_CORE.md`) stays a draft. Whether the LLM may judge trust state and qualification is recorded as an open question, not decided.
**Iteration 2: trace vocabulary (2026-12-15, `evals/ITERATIONS.md`).** Added `handoff_type` per turn and a session terminal record. **Measured:** no change in the 132 failed checks, conformance or either held-out set; 329 tests pass. `relay` and `qualified` are reserved and never emitted because the code has no qualification state and RELAY's meaning is undecided; the trace only claims what the code knows.
**Next (planned, `evals/ITERATIONS.md`):** iterations 1–4 close rule and feature gaps with a re-run each; iteration 5 runs an LLM-as-judge on config A replies, calibrated against my human labels; iterations 6–7 prototype LLM extraction and phrasing behind a validator, compared with the config A baseline.

### Eval method (what I would explain in an interview)
- **Two modes isolate causes:** free-text runs the full pipeline; structured injects signals. Fails in free-text only → extraction fix; fails in both → logic bug or missing rule; no counterpart in code → missing feature, build or drop the case.
- **Invariants as hard gates**, text and field checks, plus a static scan of every reply template (59 strings).
- **Classified failures, never a single pass rate.** The first run was 0 of 12 case-mode tests passing; the classification, not the rate, drove the plan.
- **Honest labelling:** every statement tagged from code, from my docs, proposed or inferred; ground truth for qualification labelled by me before runs with a second annotator on a sample; no LLM output as ground truth.
- **Guards against fooling myself:** held-out paraphrase set kept separate and never tuned on; v0 results always shown next to any new case set.

## 7. Outcomes so far
- **Measured, widget on `main` (2026-12-01, `evals/widget/replay-main-2026-12-01.md`):** replay of the merged widget gives replies identical to the step 2 replay (2026-11-17); only the brand name changed. The step 2 "still failing" list stands (S6 turns 3–5, S10, S11 early hold, S2 turn 5 repeat, S4 repeated privacy reply). Not re-scored against the rubric.
- **Measured:** the numbers above (section 6, phase 4). A baseline to improve against, with iteration rows in `evals/ITERATIONS.md` (iteration 0 recorded).
- **Not yet claimed:** any improvement over baseline (iterations 1+ are planned), any user study result, any LLM result. **[your input: add anything you can honestly evidence, such as the observed change in the widget after the pacing fix]**

## 8. Reflection (draft; edit to your voice)
- The most useful move was refusing to treat a low pass rate as the story: separating "missing feature" from "bug" turned 146 failures into a short backlog.
- Defining handoff as three types, instead of one boolean, removed most of the ambiguity in the scenarios.
- A rule-based baseline makes the later LLM comparison meaningful; it also exposed that the LLM's real jobs are paraphrase recognition and phrasing, not decisions.
- Limits I name up front: scenarios are author-written, one tester so far, voice not built, and cross-team influence cannot be shown by a solo project.

## 9. Artifact index (design deliverables)
| Deliverable | Where | What it shows | Status |
|---|---|---|---|
| Architecture map (board 1) | Design canvas | Layers, gaps, relationships | Done (update at milestones) |
| Three handoffs (board 2) | Design canvas | The framework | Done |
| Evidence (board 3), Order of work (board 4), Demo plan (board 5) | Design canvas | First-run result classes, sequence, demo scenarios | Done; board 5 superseded by personas plan |
| Impact analysis (board 8; `evals/IMPACT_ANALYSIS.md`) | Design canvas + eval folder | How missing features drive failures; what rule fixes can and cannot reach | New, 2026-12-01 |
| Metric tree: business outcomes, design levers, leading indicators (board 9; case study section 3b) | Design canvas + this document | How the design connects to business value, with measured vs hypothesised tiers | New, 2026-12-07 |
| **Design story** (`evals/portfolio/DESIGN_STORY.md`) | Document | The narrative version of this case study: scene, reframe, four end-to-end paths with sample conversations, five eval beats | New, 2026-12-07 (living; add a beat per milestone) |
| Journey map, conversation flows, before/after conversations (boards 10, 11, 12) | Design canvas | End-to-end conversation design across happy, alternate, recovery and escalation paths | New, 2026-12-07 |
| Case-study page wireframe (board 13) | Design canvas | Scan-first page structure: hero, background, problem, solution in three situations, demo, process, outcome; say/show/proof/status per section | New, 2026-12-08 |
| Design story timeline (board 6) | Design canvas | How the design evolved, decision by decision | New, 2026-11-23 |
| Case-study storyboard by target role (board 7) | Design canvas | Which sections and exhibits lead for each target role | New, 2026-11-23 |
| Failure list and taxonomy | `northstar/FAILURE_LIST.md`, `evals/drafts/FAILURE_TAXONOMY.md` | Findings from my testing | Living |
| Eval report and mapping | `evals/REPORT_A.md`, `evals/MAPPING.md` | Method and result | Iteration 0 |
| Plans and decisions | `evals/PLAN_*.md`, `PLANNING_LOG.md` | Reasoning over time | Living |
| Iteration log | `evals/ITERATIONS.md` | Before/after per change | Iteration 0 recorded |
| Code↔LLM contract, validator and seam tests | `evals/drafts/llm_seam/` (`LLM_CONTRACT.md`, `seam_cases.json`, `seam_heldout.json`, `test_seam.py`) | Why the work is split this way and how the LLM-to-rules handoff is tested | Draft 2026-12-02; no LLM run yet |
| Anthropic build-process review: where a designer owns work, and our process vs the 13 steps | `evals/drafts/ANTHROPIC_PROCESS_REVIEW.md` | Ownership map by step, SME review UI proposal, step-by-step alignment (Aligned/Partial/Gap), ranked improvements | Draft 2026-12-08; comparison of process only, nothing run |
| Use-case fit and model role (who decides what, job by job) | `evals/portfolio/AGENT_FIT_AND_MODEL_ROLE.md` | Why inbound lead conversation suits an agent, and which jobs are rules, a model call or a person | Draft v0.2 2026-12-09, **written retroactively** (v0.1 "agent-shaped assessment" replaced) |
| Agent Requirement Document (ARD) | `evals/portfolio/ARD.md` | The article's seven sections compiled from existing records; section 8 lists the gaps | Draft 2026-12-08, **compiled retroactively**, no new facts |
| End-to-end workflow map (board 15) | Design canvas | Swimlane from inbound visit to closed deal across visitor, agent, sales and systems, each step marked built / partial / not built / human / generic. Steps 1 to 5 follow the owner's documents; steps 6 to 8 are the generic B2B sequence, **not observed** | New, 2026-12-09 |
| Trust map (board 16; `evals/portfolio/TRUST_MAP.md`) | Design canvas + document | Six trust behaviors, each with rule, invariant, evidence and status; state machine as posture selector; order of work by trust impact | New, 2026-12-09 |
| Trust signals record (spec) | `evals/drafts/TRUST_SIGNALS.md` | Separate, observation-only record of visitor behavior; 12 candidate events, 5 observable today; design constraints | Draft 2026-12-09, **not built** |
| Category map (board 17; `evals/drafts/CATEGORY_MAP.md`) | Design canvas + document | Six-column chain (signals, state, triggers, decisions, replies, content) with built / not built / proposed status; places the owner's own category list on it. Proposed categories are made up for the owner to accept or reject (questions C1 to C5) | Draft |
| Conversation UI patterns (board 18) | Design canvas | Seven visitor-chat patterns (knowledge answer, pricing basic/custom, clarifying question, honest "I can't answer that", first visit, first answer, collecting contact details with a timing strip), each with its backend state and, where the code has one, the real current-code reply to the same question. Sample answers reuse draft entry K01; pricing facts are placeholders. Designed, not tested with visitors | Draft |
| Process review board (board 14) | Design canvas | Anthropic's 13 steps vs ours, rated Aligned / Partial / Gap / N/A, with the designer's role per step | New, 2026-12-08 |
| SME review UI (first version) | `evals/review_ui/` (`build_review_ui.py`, `review_template.html`, generated `review.html`) | Step through the 31 turns of the six golden scenarios with the agent's reply and decision trace; label right / wrong / unsure, error type, source and a plain-text reason; cluster view; export JSON incl. proposed new cases | Built 2026-12-08, config A iteration 1 data; **no reviewer has used it yet, so it shows no agreement or finding** |
| External plan review (ChatGPT) vs ours | `evals/drafts/CHATGPT_PLAN_REVIEW.md` | What we already cover, six gaps (G1–G6), framing to adopt, seed cases | Draft 2026-12-03; nothing run |
| Persona scripts and workspace view | planned | The demo | Planned |
| Principles page | planned (after requirements consolidation) | Reusable framework | Planned |

Design canvas: https://claude.ai/artifact/A715tTjGBPrQw5duzggCRT (private to you until you share it).

## 10. Tailoring to the target roles
Source: `evals/JD_REQUIREMENTS_CONSOLIDATED.md` (three postings so far; refine as more arrive).
| Requirement theme (all three postings) | Where this case study answers it | Lead-with exhibit |
|---|---|---|
| Evaluation and evidence-driven iteration | Sections 6 and 7 | Classified report, iteration table |
| Trust, safety, governance | Sections 3 and 5 | Invariants, holding copy, fails-closed delivery |
| Prompt and context design | Planned iterations 6–7 (an honest gap today) | LLM prototype with contracts, when built |
| Knowledge grounding | Knowledge-first rule; groundedness check planned | Knowledge router demo |
| Language and conversation craft | Phase 1; word list and rules | Before/after conversation excerpts |
| Collaboration, documentation, frameworks | Decision log, Open Questions, principles page (planned) | Three-handoff framework |
| Handoff and routing logic | Section 5 | Board 2 and the workspace |
Emphasis by role: Genesys-type leads with the handoff framework, recovery and trust, and the voice-transfer note; 1mind-type leads with routing, contracts, transcript diagnosis and the LLM prototype; Morgan Stanley-type leads with eval method, groundedness, judge calibration and risk.

## 11. Open items to complete this story
- **[your input]** Your background, years and prior projects to anchor the role section.
- **[your input]** Your preferred first-person phrasing and what you want to show as your own work versus assisted.
- Persona wording for A and F; role-play participants if you want real-data evidence.
- Screenshots or short recordings of the widget before/after and the workspace (not captured yet).

## Update log
| Date | Milestone | What changed in this document |
|---|---|---|
| 2026-11-23 | First draft consolidated from the full session record | Created; artifact index and timeline boards added |
| 2026-12-01 | Impact analysis before iteration 1 | Added the impact paragraph to section 6 and the artifact row; canvas board 8 added |
| 2026-12-01 | Widget work ported to `main` as its own branch | Decision (owner): `main` shows the product, not the case-study process, so this document, `TASKS.md` and `evals/` stay on this branch (`claude/bold-heisenberg-lvt224`) and are not merged to `main`. The widget changes (Phase 1) were ported onto `main`'s renamed `leadwise/` folder as `claude/widget-conversation-quality`: 43 of 43 widget tests pass, replay runs, both pages load with no console errors (from the run, this session). Paths in this document still say `northstar/` (this branch's old folder name); on `main` the same files are under `leadwise/`. |
| 2026-12-01 | Widget replay re-run on `main` after PR #13 | Added `evals/widget/replay-main-2026-12-01.md` and the outcome line in section 7. Result: replies identical to the 2026-11-17 replay (brand name only). Correction: an earlier statement that the step 2 replay predated the merged copy was wrong. Also recorded that the widget is scripted JS with no network calls (checked in `northstar/*.js`), so the 146 failed checks of config A measure the backend, not widget replies. |
| 2026-12-01 | Decision (owner): use the widget conversation design to show the agent's behavior design | Evals should monitor that the agent acts as the behavior rules say, not only reply quality. Found that `intent-agent-v2/conformance/` already scores widget and backend against one behavior taxonomy; ran it (`evals/widget/conformance-2026-12-01.md`): widget route accuracy 0.745, false escalation 0.137, missed intervention 0.111; backend 0.447, 0.038, 0.0. Corrects my earlier statement that the widget and backend evals are unrelated. Next step proposed in `TASKS.md`. |
| 2026-12-02 | Contract, validator and seam tests drafted (no LLM) | Artifact index row added. Dev set first run 37/40 response, 12/12 interpretation; held-out 3/12 (2 of 10 violating replies blocked). Evidence for the design story's "how the seam is tested" section. **Design canvas not yet updated** (private artifact; ask me to refresh board 1 and 4). |
| 2026-12-03 | Reviewed ChatGPT's eval-architecture suggestion against our plan | Added artifact row. Finding: its structure matches ours and its main point (policy vs language separated) is already our design; six gaps found (evidence/conflict cases, failure-source tag, no intervals on rates, no promotion rule, rep briefs unevaluated, judge calibration stats). Computed from existing numbers: held-out 1/14 interventions caught has a 95% Wilson interval of 1.3% to 31.5%. No agent source changed; no run. **Design canvas not yet updated** (ask me to refresh boards 1 and 4). |
| 2026-12-02 | Iteration 1 rule fixes run and logged | Added the iteration 1 paragraph to section 6 and the test count in section 5. Numbers from `evals/ITERATIONS.md` row 1. **Design canvas not yet refreshed** (private artifact; ask me to update board 8 and the timeline). |
| 2026-12-07 | Product problem vs design problem; business-value framing | Rewrote section 3 to separate the two problems; added section 3b (metric tree with measured, hypothesis and not-claimed tiers) and artifact row; canvas board 9 added |
| 2026-12-07 | Design story written as its own file | Created `DESIGN_STORY.md` (narrative; this file stays the drafting and ideation record); added canvas boards 10 to 12; artifact rows added |
| 2026-12-08 | Scan-first structure proposed; boards refreshed with iteration 1 | Boards 1, 3, 8, 9 refreshed with iteration 1 numbers (146 to 132 failed checks; human request recognized 6 of 6; new held-out set 4/17 to 14/17); board 13 wireframe added; this file and `DESIGN_STORY.md` become the "read more" layers behind a scannable page |
| 2026-12-08 | Reviewed Anthropic's agent-build article against our process | Added artifact row. Finding: strongest alignment in hillclimbing (classify before patching, impact analysis, held-out written first); biggest gaps are unsigned acceptance criteria (built before locking), no SME review UI, no independent reviewer or blind held-out set, no ARD, no go/no-go or rollout design. No agent source changed; no run; no new numbers. `DESIGN_STORY.md` not changed (no measured result to add). **Design canvas not yet updated** (private artifact; ask me to add a board). |
| 2026-12-08 | Board 14 added; first version of the SME review UI built | Canvas board 14 (process review) added. `evals/review_ui/` builds a static review page from a fresh deterministic replay of the six scenarios (31 turns) plus the recorded iteration 1 check rows (80 failed checks in these scenarios). Checked in a headless browser: labels persist, export lists proposed cases, no console errors. No agent source changed; no eval numbers changed. Not yet used by any reviewer, so nothing here is a finding. |
| 2026-12-08 | Agent-shaped assessment and ARD drafted | Two new files in `evals/portfolio/`, written retroactively and labelled so. Assessment finding: most jobs are plain code, a model fits only paraphrase recognition and reply phrasing, and orchestration is weak, so the product is only partly agent-shaped by the article's checklist. ARD gaps: no current-state workflow, no signed acceptance criteria, no independent reviewer, no approved KB entries. **Acceptance criteria not yet written** (thresholds are the owner's decisions). No agent source changed; no eval numbers changed; case study sections not restructured. |
| 2026-12-09 | Assessment reframed after owner feedback | Owner: the enterprise prioritization screen does not fit an early-stage solo project, and inbound lead capture is still a good agent use case. Agreed. `AGENT_SHAPED_ASSESSMENT.md` renamed `AGENT_FIT_AND_MODEL_ROLE.md` (v0.2): dropped the use-case prioritization screen and the commercial checklist; kept the job-by-job split; added "conversational agent" wording so the portfolio does not claim agentic orchestration. No agent source or eval number changed. |
| 2026-12-09 | End-to-end workflow map added (canvas board 15) | Visual map of inbound capture through to a closed deal, after the article's advice to map the end-to-end workflow. Status per step from the code and plans; steps 6 to 8 and the CRM steps are the generic sequence and are labelled not observed, which is the current-state gap in `ARD.md` §2. Checked with a local render (no overflow; arrows land on cards). No agent source or eval numbers changed. |
| 2026-12-09 | Trust reframed; trust map, trust-signals spec and review-UI trust ratings | Added section 5b. Finding from the code: the trust state machine models the visitor's mindset stage, and its trust score is sentiment mapped to three values, so it does not measure earned trust. Owner decisions: keep it as a posture selector, add a separate trust-signals record, order work by trust impact, rate trust behaviors in the review UI. New: `TRUST_MAP.md`, `TRUST_SIGNALS.md`, canvas board 16, review UI rates the seven rubric dimensions per turn. No agent source changed; no eval numbers changed; no trust result claimed. |
| 2026-12-09 | Category map (signals, state, triggers, decisions, replies, content) | Added the artifact row and canvas board 17. No code, eval or number changed. Proposed categories are labelled proposed; the owner answers C1 to C5 in `CATEGORY_MAP.md`. |
| 2026-12-10 | Conversation UI patterns | Added the artifact row and canvas board 18. Real replies were produced by replaying five questions through the config A adapter (no code change). Owner direction on basic pricing recorded as Q-P1 in `PLAN_BEHAVIOR_LAYER.md`. No eval numbers changed. |
| 2026-12-11 | Details-collection pattern (board 18) | Added pattern 7 (one at a time vs chat cluster vs inline card) and a timing strip, based on the owner's own rules R18, R38 to R42 and section 4.2 of `northstar/CONVERSATION_DESIGN.md`. Backend labels and system lines added to patterns 1 to 4. Patterns 5 and 6 (first visit, first answer) were added to the live board by a separate edit and were kept. Designed, not tested. |
| 2026-12-11 | First-visit and first-answer patterns added to the conversation UI patterns board (board 18) | Patterns 5 and 6, adapted from a reference assistant's opening pattern (named agent, starter chips, answer first, "Ask me things like" plus action buttons); email and trial asks deliberately not adopted; brand label on the board changed from Northstar to Leadwise AI |
| 2026-12-14 | System prompt v1 stable core drafted (no LLM) | Added the draft `evals/drafts/llm_seam/SYSTEM_PROMPT_V1_CORE.md` (stable core, turn-block slots, source table, what is left out). Finding for the design story: the core can be approved now, but a useful config B run needs `ALLOWED_MOVES`, `ALLOWED_FACTS` and memory, which are iterations 3–4. Also recorded the rationale for not using separate LLM subagents (rules own decisions; two small LLM jobs, interpretation and phrasing). Artifact index row and design canvas **not yet updated** (ask me). |
| 2026-12-15 | Decision (owner): rules and missing features first; iteration 2 run | Added plan-change and iteration 2 paragraphs to section 6, test count in section 5. Numbers from `evals/ITERATIONS.md` row 2. `DESIGN_STORY.md` beat 6 added, later beats renumbered. **Design canvas not yet refreshed** (private artifact; ask me to update the iteration timeline and board 8). |
| 2026-12-15 | Decisions (owner): relay, KB miss, qualification requirements, disqualification | Answers recorded in `evals/PLAN_BEHAVIOR_LAYER.md` 6.1 with seven flags. Relay is redefined from "rep approves drafts" to "customer is told a person will follow up, contact is requested, rep notified with evidence". Nothing was built or measured. `DESIGN_STORY.md` section 3 relay bullet updated (designed, not built). **Design canvas not yet refreshed.** |
| 2026-12-15 | Decisions (owner): relay model, security field, disqualification | Relay is a new handoff type; the approval-gate mode stays. Security and compliance is record-only. Disqualification: the agent honestly and politely tells the customer even if they stay (supersedes the earlier "only at exit" answer). Recorded in `evals/PLAN_BEHAVIOR_LAYER.md` 6.1. Nothing built. |
| 2026-12-16 | Decisions (owner): D4 stays, leave signals, 24-hour relay promise, category map answers | Recorded in `evals/PLAN_BEHAVIOR_LAYER.md` 6.1, `CATEGORY_MAP.md`, `QUALIFICATION_CRITERIA.md`. The 24-hour promise amends rule R32 (a design trade-off worth telling: the system must be able to keep it). Nothing built. **Design canvas not yet refreshed.** |
| 2026-12-16 | F-d implemented (soul wins over code on COMMITMENT) | Added to `evals/ITERATIONS.md` as iteration 3 step 0. No regression in tests (329), conformance, held-out or config A (132); the behavior is not exercised by any scenario so no improvement is claimed. One unit test changed by owner decision, logged. `DESIGN_STORY.md` beat 7 added. **Design canvas not yet refreshed.** |
| 2026-12-16 | Iteration 3 step 2: qualification evaluator | Qualified / disqualified / uncertain from remembered facts using the owner's criteria; reports only. Held-out run 1: 10 of 14 with 2 **wrongful disqualifications** (vague "just looking" read as "no plan to buy"); fixed by separating an explicit "no plan" from vague browsing; run 2 14 of 14, but fixed after seeing run 1, so not independent. D-2 and D-3 not observable yet. 343 tests pass; all other guards unchanged. **Design canvas not yet refreshed.** |
| 2026-12-16 | Iteration 3 step 1: conversation memory | Facts the visitor states are stored with source, turn and verbatim evidence; unknown never erases a stated value (R39), conflicts keep history (R40). Rep-only. 35 held-out phrasings written first: recall 0.875 and precision 0.757 on run 1, 1.000 and 0.941 on run 2 after fixing an email-splitting bug; two over-extractions left unfixed (report-only set, same author as the rules, not blind). 335 tests pass; conformance, held-out sets and config A (132) unchanged. Memory feeds no reply yet. **Design canvas not yet refreshed.** |

