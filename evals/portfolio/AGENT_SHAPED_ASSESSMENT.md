# Agent-shaped assessment: which parts of this product should be an agent?

**Status: draft v0.1, written retroactively on 2026-12-08.** I wrote this after the behavior layer was built and after iteration 1, not before. It records the reasoning behind a design choice made on 2026-11 (rules first, LLM later), tested against the checklist in Anthropic's article ["How Anthropic's engineers turn ideas into AI agents"](https://claude.com/resources/articles/how-anthropics-engineers-turn-ideas-into-ai-agents) (step 01). Its job is to show the reasoning, not to claim the reasoning came first.

Labels: **[code]** (file cited), **[eval]** (a measured result), **[docs]** (the owner's documents), **[article]**, **[inferred]** (my reading), **[not assessed]**. The commercial half of the checklist needs business data this project does not have, so it is marked, not guessed.

## 1. The question
The article says to rule out simpler tools first (plain code for deterministic work, an ML model for prediction, a single API call for one-pass classification or summarization) and warns that a common failure is building an agent for work that is fully deterministic once the rules are written down [article, paraphrased]. It also says to judge the process step by step, since most real processes mix solution types [article, paraphrased].

So the useful question here is not "should this be an agent?" but **"for each job inside a lead conversation, what is the right tool?"**

## 2. Answer in one paragraph
Most of this product should be plain code: when to hand a visitor to a person, what a rep may be told, what the visitor may be sent. Two jobs are language problems where a model can help: recognising what a visitor means when they paraphrase, and phrasing a reply inside an approved contract. Everything that commits the company (price terms, contract, certifications) stays with a person. By the article's own checklist the product is **only partly agent-shaped**: it scores high where judgment and language matter and low on orchestration, because it is one decision pipeline per message, not a multi-step task across systems [inferred, from `intent-agent-v2/src/orchestrator.py` `run_turn`]. That is why the architecture rule is "code decides, the model interprets and phrases" (`intent-agent-v2/CLAUDE.md`, "Architecture rule").

## 3. Job by job

| # | Job inside a conversation | Right tool | Why | Evidence |
|---|---|---|---|---|
| 1 | Decide mode, trigger precedence, who may see what, whether a reply is delivered or held | **Plain code** | Fully deterministic once rules are written. A model here could break a promise to the visitor (a person was requested) | Delivery matrix fails closed for an unknown mode [code: `src/collaboration/delivery_policy.py`]. Trigger classes and precedence are a fixed table [code: `src/domain/trigger_catalog.py`]. Policy-layer conformance must be 100% [code: `intent-agent-v2/CLAUDE.md`] |
| 2 | Recognise what the visitor means (human request, frustration at the agent vs. at a past vendor, pricing interest, commitment demand) | **Single model call, classifying into a fixed label set**, with rules kept as the safety net | Meaning varies in wording; keyword rules overfit | Held-out phrasings: lexical rules caught 1 of 14 interventions on the original set [eval: `intent-agent-v2/CLAUDE.md`, "Held-out set"]. Iteration 1 fixed human-request phrasing (new set 4/17 → 14/17) and left negotiation, commitment and contract phrasing open [eval: `evals/ITERATIONS.md`] |
| 3 | Decide whether a lead qualifies | **Plain code** over extracted signals | Criteria are written down (`evals/drafts/QUALIFICATION_CRITERIA.md`); an uncertain case goes to a rep, not to a guess | **Not built:** no qualification state exists in code [eval: `evals/REPORT_A.md`; `evals/PLAN_BEHAVIOR_LAYER.md` M2]. Criteria thresholds are open decisions |
| 4 | Answer a product question | **Plain lookup of approved entries**, person on a miss | An invented claim is the worst error (security, pricing, compliance). The answer must exist in approved text or not be given | Rule decided 2026-11-22 [docs: `evals/PLAN_BEHAVIOR_LAYER.md` §2]. 15 draft KB entries, none approved [docs: `northstar/KNOWLEDGE_BASE.md`]. No router or retrieval in code yet |
| 5 | Phrase the reply | **Templates today; a model inside a per-state contract plus a validator later** | Wording quality is a language problem; facts and decisions must not come from the model | Contract, validator and seam tests drafted, no LLM run [docs: `evals/drafts/llm_seam/LLM_CONTRACT.md`]. Dev set 37/40 response checks, held-out 3/12 [eval: `CASE_STUDY.md` update log 2026-12-02] |
| 6 | Queue the handoff, set the response target, write the rep's brief | **Plain code**, templated brief | Deterministic and auditable | Response targets 15 to 120 minutes by trigger [code: `trigger_catalog.py` `SLA_MINUTES_BY_TRIGGER`]. Brief quality is not evaluated yet [docs: `evals/drafts/CHATGPT_PLAN_REVIEW.md` G5] |
| 7 | Anything that commits the company: pricing terms, contract or legal, certifications, dates | **A person**, never the agent | The business, not the agent, owns the commitment | Intervention class, always holds [code: `trigger_catalog.py`]. Value 4 in `src/core/soul.md` |

Not in this list on purpose: tool use across several systems, long multi-step plans, and sub-agents. Nothing in the current design needs them.

## 4. The article's checklist, applied

### Technical fit
| Criterion [article] | Rating [inferred] | Evidence |
|---|---|---|
| **Orchestration** (multi-step, multi-system, reasoning between steps) | **Weak** | One pipeline per message: extract, trust state, trigger, mode, delivery, reply, trace [code: `orchestrator.py` `run_turn`]. The only "systems" are a lead store and a stand-in workspace |
| **Judgment** (context, ambiguity, policy versus fixed rules) | **Strong** | Handoff timing, honesty at the edge of knowledge, uncertain qualification, target-aware frustration are the design problem itself [docs: `CASE_STUDY.md` §3, sub-problems 1 to 4] |
| **Steerability** (a written SOP or policy exists) | **Strong** | `soul.md` (seven values), `northstar/CONVERSATION_DESIGN.md` (rules R1–R50), trigger catalog, qualification draft |
| **Verifiable output** (structured, checkable) | **Strong** | Decision trace per turn, 24 candidate invariants, 66 conformance cases [code and docs] |
| **Definability** (trigger, inputs, done in one sentence each) | **Medium** | Trigger: a visitor message. Inputs: message, session state. Done: a correct terminal outcome (`evals/drafts/SUCCESS_METRICS.md` M0, **proposed, unsigned**). "Qualified" itself is still an open decision (Q4) |

### Commercial fit
| Criterion [article] | Status | What we have |
|---|---|---|
| Business value (measurable outcome) | **Hypothesis only** | Metric tree with measured vs. not-claimed tiers [docs: `CASE_STUDY.md` §3b]. No production data |
| Volume and frequency | **[not assessed]** | ICP draft has placeholder bands (about 300 inquiries a month) from vendor-authored sources, not Northstar data [docs: `northstar/ICP_DRAFT.md` §2, §6] |
| Error tolerance | **Assessed in design** | Low tolerance for invented claims and missed human requests; higher for a slightly clumsy reply. Encoded as hard-failing invariants vs. reported rates |
| Compensating controls | **Strong in design** | Fail-closed delivery, rep approval gate, holding copy that stays static, validator behind any model output |
| Durability (still worth having in a year) | **[not assessed]** | Needs a view of model progress and of the customer's process; I will not guess |

## 5. What this means for the build
1. **The LLM comes after the rules**, and only for jobs 2 and 5. This is not a limitation of the project; it is the article's step-01 advice applied. Owner decision, 2026-11-22 [docs].
2. **The model never sets a trigger, mode, delivery or fit** (INV-30 [docs: `evals/drafts/INVARIANTS.md`]).
3. **A regression test for the assessment itself:** if the LLM prototype ever beats the rules on job 2 *and* the validator holds on job 5, the assessment is supported. If it does not, the assessment says to keep rules there. Either result is reportable.

## 6. What would change this assessment
- If the product gains tools that write to a CRM or book meetings, **Orchestration** moves from weak to medium and job 6 needs re-assessing.
- If real traffic showed visitors phrase handoff requests in ways no fixed label set captures, job 2 needs more than classification.
- If a company approver reviews it and disagrees with job 4 (answer only from approved text), that is a business decision, not a design one.

## 7. Caveats
- Written retroactively. The earlier decision records are `PLANNING_LOG.md` and `evals/PLAN_BEHAVIOR_LAYER.md`; this file does not replace them.
- Ratings are mine ([inferred]) and have not been reviewed by anyone else.
- The commercial half is incomplete by necessity; a real client would supply the missing numbers.
