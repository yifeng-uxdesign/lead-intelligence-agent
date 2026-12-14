# Review: Anthropic's "idea to agent" process vs. our lead-agent build process, and where a product designer can own work

Written 2026-12-08. New file; no owner file, expected value or agent source was changed. Nothing here has been run.
Source article: "How Anthropic's engineers turn ideas into AI agents" (Abby Sticha, dated 2026-12-07; https://claude.com/resources/articles/how-anthropics-engineers-turn-ideas-into-ai-agents). I read it through a fetch subagent's verbatim-structure report, not the raw page myself; step names and the six eval-data rules below follow that report.
Labels: **[article]** (what the article says), **[repo]** (file cited, read this session), **[proposed]** (mine, for you to accept or change), **[inferred]**.

**Scope caveat [inferred].** The article describes Anthropic's forward deployed engineers taking one agent into a large enterprise: dedicated teams, SMEs with review time, production systems, risk and compliance sign-off. Ours is a solo portfolio project with no production traffic. So some steps cannot be done for real here (platform, production setup, live shadow mode, rollout). For those, the honest move is a designed paper exhibit, labelled "designed, not measured".

---

## Part 1. Where a product designer can take ownership

The article's 13 steps, with the role I would claim at each. **Lead** = you own the deliverable. **Co-own** = you produce it with an engineer or risk owner. **Contribute** = you supply input. **Learn** = understand it, do not claim it.

| Step [article] | What it produces | Your role | The designer's angle |
|---|---|---|---|
| 01 Prioritize ("is it agent-shaped?", ready to build) | Go/delay/redirect decision | **Contribute** | You judge *Judgment*, *Steerability*, *Definability* (trigger, inputs, done in one sentence each) better than most engineers. The commercial half needs business data |
| 02 Discover the use case | Workflow observation, baseline metrics, the **Agent Requirement Document (ARD)** | **Lead** | This is user research and service design. Observe the workflow end to end, record edge cases experts handle by instinct, write the ARD |
| 03 Design the agent architecture | **Target-state process**: what the agent does, what people do, where a person reviews, what happens to cases the agent cannot handle | **Lead the process and escalation design**; engineers own tools and sub-agent split | Our three-handoff framework is exactly this kind of work |
| 04 Design the agent platform (MCP servers, runtime, hosting) | Shared infrastructure | **Learn** | Do not claim it. Know what it is so you can specify tool tasks, not endpoints |
| 05 Design the acceptance criteria | Written, signed bar: accuracy targets, **critical errors that must never happen**, human-in-the-loop checkpoints, entitlements, interaction, business metrics | **Co-own** (with risk/compliance) | Critical-error lists, escalation/override interaction and "what the user sees" are design decisions. Numbers need an approver |
| 06 Build the prototype | A "day zero" demo SMEs can react to | **Lead** | The article says SMEs "react to a demo much faster than to a written spec" [article, paraphrased]. A prototype-first designer is well placed here |
| 07 Create the evals | Golden dataset, graders, **review UI**, harness | **Lead the review UI, rubric and case rationale; co-own the dataset; engineer owns the harness plumbing** | The article says SMEs should spend time "reviewing output, marking errors, and giving plain-text feedback, not writing test cases", and recommends a simple review UI [article, paraphrased]. That UI is a designer's deliverable |
| 08 Hillclimb | Trace reading, failure clusters, patches, re-run | **Co-own** | Reading transcripts and clustering failures into a taxonomy is design analysis. Patching prompts/tools needs an engineer's review |
| 09 Production environment | Deployed tools, runtime, **agent UI** where users act on output | **Lead the UI only** | Rep-facing and reviewer-facing screens |
| 10 Shadow mode | Agent runs beside the current process; SMEs grade both | **Lead the grading experience** | The comparison view is a UI problem |
| 11 Go-live sign-off | Close-to-mechanical go/no-go with evidence | **Contribute** | Build the evidence page |
| 12 Plan the rollout | Rollout, cutover, rollback trigger, **training, change management, override is expected** | **Lead the user-facing half** | Training material, override and escalation UX, "what changes in your day" |
| 13 Maintain | Owner, runbooks, regression evals on every change, drift alerts | **Co-own** | Keep the SOP, rubric and review UI current; the owner of the eval suite is a role you can hold |

### Your question: AI prototype and UI for SME review and evals
**Yes. This is the highest-leverage lane for you [proposed].** Reasons:
1. The article makes SME review the bottleneck ("expert availability" is one of its named long poles [article]) and designs the eval process so that SMEs only review. A good review tool is what turns scarce SME time into labelled cases.
2. It is buildable by one person with static HTML/JS over the JSON your harness already produces (`evals/results/*.json`, the decision trace in `intent-agent-v2/src/domain/decision_trace.py`).
3. It is visible in a portfolio and not something a pure engineer or pure designer usually shows.

**What the review UI should do [proposed, mapped to the article's steps 07, 08, 10]:**
- Show one case at a time: transcript, the agent's **decision trace** (signals, trigger hits, mode, delivery reason) and the reply.
- Reviewer actions: verdict (right / wrong / unsure), an error-type tag from `evals/drafts/FAILURE_TAXONOMY.md` plus a **failure-source tag** (extraction / rule / memory / copy / bad expectation, gap G2 in `CHATGPT_PLAN_REVIEW.md`), and a **plain-text rationale** (the article: "Keep the rationale, not just the label").
- "Promote to a new case" button that writes a **new** case file (never edits `cases.json`, which would change `cases_hash`; `intent-agent-v2/CLAUDE.md` workflow rule 4).
- A cluster view: failures grouped by tag, most common first (the article: fix "the most common mode first, not the most recent case").
- A side-by-side mode for widget vs backend or iteration N vs N-1 (the article's shadow-mode grading and regression check).
- Out of scope for the UI: deciding policy. The reviewer labels; deterministic code still owns decisions.

**A learning ladder [proposed]**, each rung usable on its own: (1) review UI over JSON, (2) rubric and grader definitions in YAML (you already have `judge_rubric_v0.yaml`), (3) failure clustering with Claude Code over traces, (4) run harness and read results (`pytest`, `report_a.py`), (5) leave runtime, MCP and hosting to engineers and say so.

**Claim boundary:** in this project you were the only reviewer. Present the UI as a tool and an exhibit, and do not present its output as multi-SME agreement until other people have used it.

---

## Part 2. Our process against the article

Rating: **Aligned**, **Partial**, **Gap**, **N/A** (needs an enterprise context). Evidence is from files read this session.

| # | Article step | Our process [repo] | Rating |
|---|---|---|---|
| 01 | Agent-shaped checkpoint; rule out code, ML, a single API call first | Our architecture rule already answers it: deterministic code owns decisions; an LLM only interprets into a frozen label set and phrases (`intent-agent-v2/CLAUDE.md`, `CASE_STUDY.md` §2). The article warns that a common failure is "building an agent for work that is fully deterministic" [article]. **But the reasoning is not written as an assessment** | **Partial** |
| 01b | Ready-to-build checklist (systems, process knowledge, data, people, security) | `TASKS.md` "Waiting on": API key, approved KB entries. Qualification definition (Q4) and outcome data (Q5) are open and block ground truth (`evals/drafts/EVAL_SPEC.md` §8) | **Partial** |
| 02 | Discovery, baseline metrics, **ARD** | Strong pieces: ICP draft (`northstar/ICP_DRAFT.md`), conversation design (999 lines), owner test rounds F1–F9, a measured eval baseline (146 failed checks). **No single ARD**; the content is spread across `PLAN_*`, `PLANNING_LOG.md` (494 lines), the case study and 15+ drafts. No observed real workflow, and the ICP response-speed evidence is vendor-authored (`CASE_STUDY.md` §3b). Process baseline (volume, cycle time) not claimed | **Partial** |
| 03 | Target-state design, escalation paths | Three handoff types, trigger classes with fixed precedence, knowledge-first rule, journey and flow boards (`PLAN_BEHAVIOR_LAYER.md`, `DESIGN_STORY.md`). **Missing: the *current* rep workflow at the same level of detail**, which the article asks for so a reader can compare side by side | **Aligned** on the agent, **Gap** on the current-state side |
| 04 | Platform (MCP, runtime, hosting) | Not applicable at this scale. Closest analogue: the "before any public hosted demo" list in `intent-agent-v2/CLAUDE.md` | **N/A** |
| 05 | Acceptance criteria agreed in writing **before** the build, then locked | 24 candidate invariants, six hard failures, proposed metric thresholds, all marked **proposed and unsigned** (`SUCCESS_METRICS.md` header, Q12). We changed rules (iteration 1) while thresholds were still open. The article calls a moving bar "a common reason a go-live is delayed" [article, paraphrased] | **Gap** (the most important one) |
| 06 | Day-zero prototype to react to | Widget demo and two owner test rounds drove the early design (`PLANNING_LOG.md`, `FAILURE_LIST.md`). **Caveat:** the widget is scripted JS with no network calls, separate from the Python backend (`CASE_STUDY.md` update log 2026-12-01), so the prototype the owner reacted to is not the system under eval. Conformance (`conformance/`) bridges them | **Aligned**, with a known seam |
| 07 | Evals: golden dataset, six data rules, graders, review UI | See the sub-table below | **Partial** |
| 08 | Hillclimb: run, read traces, **cluster before patching**, patch, re-run, versioned releases | Closest match in the project. First run classified into missing feature / extraction miss / repetition / bad expectation before any change; impact analysis simulated the fixes before editing source (`IMPACT_ANALYSIS.md`); iteration 1 wrote a new held-out set first, then fixed, then re-ran, with no pass turning to fail (`ITERATIONS.md`). The article's "ground truth is sometimes wrong" case is our *bad expectation* class. **Gaps:** no stated budget or stop rule; iteration 1's row says "Uncommitted at log time", so the result is not tied to a tagged version | **Aligned**, with two small gaps |
| 09 | Production setup, agent UI | N/A for production. The rep workspace is a stand-in (`northstar/workspace.html`) | **N/A** |
| 10 | Shadow mode on live cases, SMEs grade both | The backend has a SHADOW delivery mode (`delivery_policy.py`, rep sees a suggestion), which is a *product* feature, not a *process* phase. A weak analogue of the process phase: widget vs backend scored on one taxonomy (`evals/widget/conformance-2026-12-01.md`: widget route accuracy 0.745, backend 0.447). That compares two systems on author-written cases, not live traffic [inferred] | **Gap** (analogue only) |
| 11 | Go/no-go sign-off, evidence recorded | None. Nothing states what must be true to ship | **Gap** (can be a designed exhibit) |
| 12 | Rollout, rollback trigger, training, change management | Rep approval and override endpoints exist (`/rep/approve`), but no rollout or training design | **Gap** (designer's strength) |
| 13 | Owner, runbooks, regression on every change | Informal but real: `CLAUDE.md` rules (tests, conformance and held-out must not regress; log each iteration), `ITERATIONS.md` append-only, `cases_hash` | **Partial** |

### Step 07 in detail: the article's six eval-data rules, and its other asks

| Article rule / ask | Ours [repo] | Rating |
|---|---|---|
| Freeze inputs as the agent sees them; no cherry-picking; avoid synthetic data beyond early prototypes | Cases are author-written (66 conformance cases, 6 scenarios plus 2 added, 22 + 17 held-out phrasings, drafted by the same agent that wrote the rules). No real or role-played transcripts. Role-play study is under "Someday" in `TASKS.md` | **Gap** |
| Match production proportions of common, edge and hard cases | No production distribution exists. Cases are chosen to probe boundaries | **Gap** (unavoidable here; say so) |
| Keep the rationale, not just the label | `ground_truth.qualification` has `{label, rationale}` in the schema, but is blocked on Q4. Failure notes carry reasons. Per-case rationale is not systematic | **Partial** |
| Version and lock the set | `cases_hash`, rule "never weaken `cases.json`", baselines recorded per iteration | **Aligned** (a strength) |
| Held-out set not used for hillclimbing | Present, report-only. **Not blind** (same author as the rules, `intent-agent-v2/CLAUDE.md`); `seam_heldout.json` also "not blind" (`TASKS.md`). n is small (1/14 interventions has a 95% Wilson interval of 1.3% to 31.5%, `CHATGPT_PLAN_REVIEW.md` G3) | **Partial** |
| Sensitive-data handling | No real data | **N/A** |
| Graders: code checks + SME-drafted rubric for judgment; weight by error cost | Code graders and invariants are strong (0 violations in 82 runtime checks per mode, 0 in 63 templates after iteration 1). Judge rubric v0 exists; calibration planned for iteration 5. **No explicit cost weighting** between a missed intervention and a false escalation | **Partial** |
| SMEs review output through a simple review UI; one-command harness | Harness: yes (`pytest`, `report_a.py`). **Review UI: none.** You review markdown reports and a failure list | **Gap** (your lane, see Part 1) |
| Each SME correction becomes a new eval case | Informal rule (failure list → cases with `source: owner_failure:<id>`); no written promotion rule (`CHATGPT_PLAN_REVIEW.md` G4) | **Partial** |

### Where we are ahead of, or distinct from, the article [inferred]
- **Impact analysis before patching.** We simulated each planned rule fix before touching source and found rules reach 15 of 146 failed checks (10%); the rest were missing features. The article clusters failures but does not describe simulating the fix first.
- **The policy / language split.** Decisions stay in deterministic code and the LLM is only allowed to interpret and phrase; configs A/B/C must have identical decisions. That is a stronger structural guarantee than the article's "patch the prompt".
- **Held-out written before the fix, and a coincidental pass caught** (the HubSpot case in iteration 1). The article asks for a held-out set; catching a pass that was an accident is a finer practice.

### Structural observations about the process
1. **Criteria came after building.** Article order: criteria (05) → prototype (06) → evals (07) → hillclimb (08). Ours: prototype → evals → hillclimb → criteria still unsigned. The result: we can show improvement against a baseline, but cannot show "meets the bar".
2. **One person fills every role** (DRI, SME, designer, author of rules, author of the held-out set). The article names "no single decision owner" and unavailable SMEs as the main delays; the portfolio equivalent is no independent reviewer.
3. **Documentation sprawl.** About 4,600 lines across `evals/` drafts, `northstar/` and `PLANNING_LOG.md` [counted by `wc -l`]. An ARD would consolidate it. Both the case study and the design story already act as "read more" layers.
4. **Doc drift.** Root `CLAUDE.md` says "keep the 307 tests", but `intent-agent-v2/CLAUDE.md` says 323 passed and 2 xfailed, and the case study says 325. I did not re-run the tests this session, and I did not edit your `CLAUDE.md`; flagging for you.

---

## Part 3. Improvements, ranked

| # | Improvement | Article step | Effort | Needs from you | Changes source? |
|---|---|---|---|---|---|
| 1 | **Lock acceptance criteria** in one signed page before iteration 2: critical-error list (from `INVARIANTS.md`), tiered targets, who approves. Mark baselines and date | 05 | S, but decisions are yours | Q4, Q5, Q12 (open in `EVAL_SPEC.md`, `SUCCESS_METRICS.md`) | No |
| 2 | **Build the SME review UI** (Part 1) as a static page over existing results and traces; export promoted cases to a new file | 07, 08, 10 | M | Go-ahead; Q-R1 (dashboard as next deliverable?) is the same decision | No (reads results; may need a trace export script) |
| 3 | **Get independent reviewers:** move the role-play study from "Someday" to Active with 3 to 5 people who did not write the scenarios, using the review UI, and use their phrasings as a blind held-out set | 07 | M | Participants | No |
| 4 | **Write the ARD** by consolidating existing material into the article's seven sections, with gaps marked | 02 | M | Business context bracketed in the case study | No |
| 5 | **Agent-shaped assessment** (one page): for each sub-task say code / single call / agent, with the existing architecture rule as the evidence | 01 | S | None | No |
| 6 | **Add intervals to every reported rate, a budget and stop rule per iteration, and tag each iteration** (git tag matching the `ITERATIONS.md` row) | 08 | S | Approve the stop rule | No |
| 7 | **Cost-weight the graders:** state which error is worse (missed intervention vs false escalation) and report them separately, never blended | 07 | S | Your call on weighting | No |
| 8 | **Paper exhibits for steps 11 and 12:** a go/no-go scorecard against the locked criteria, and a rollout and override design (rollback trigger, rep training, override expected). Label "designed, not measured" | 11, 12 | M | None | No |
| 9 | **Current-state rep workflow** at the same detail as the target state, so the before/after is comparable | 03 | S | Your knowledge of how reps work, or interviews | No |
| 10 | Fix the stale test count in root `CLAUDE.md` | 13 | XS | Your file; your decision | No |

Items 1 to 3 give the largest credibility gain. None changes agent source, so none needs the per-iteration go-ahead in `CLAUDE.md`.

## Open questions for you (not assumed)
- **Q-A1:** Do you want the review UI (item 2) to be the "next deliverable", replacing or combining with the dashboard in Q-R1?
- **Q-A2:** Will you recruit independent reviewers (item 3)? Without them, the held-out set stays "not blind" and the article's main eval safeguard stays partial.
- **Q-A3:** Which error is worse for the business, a missed human request or an unneeded escalation (item 7)? The answer sets the grader weights and belongs to you.
- **Q-A4:** Sign the acceptance criteria before iteration 2 (item 1), or accept in writing that iterations 2 to 4 proceed against unsigned targets?

## Claim boundary
This review compares process, not quality. It does not show that our agent meets any standard, and it does not mean Anthropic's process was followed. Items marked **Aligned** mean a matching practice exists in the repo files cited.
