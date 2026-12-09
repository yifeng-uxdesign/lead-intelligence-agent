# Why a conversational agent for inbound leads, and where the model sits

**Status: draft v0.2, 2026-12-09 (replaces the v0.1 "agent-shaped assessment" of 2026-12-08).** Written after the behavior layer was built and after iteration 1, so it records reasoning, not a plan that came first.

**What changed from v0.1, and why.** v0.1 ran the full enterprise checklist from Anthropic's article ["How Anthropic's engineers turn ideas into AI agents"](https://claude.com/resources/articles/how-anthropics-engineers-turn-ideas-into-ai-agents) (step 01, a screen for choosing among tens or hundreds of proposed use cases, with ROI and volume bars). The owner pointed out that this does not fit an early-stage solo project that has already chosen its use case, and still considers inbound lead capture a good fit for an agent. I agree with both points: the prioritization screen and the commercial half (volume, ROI, durability) are dropped here. What stays is the part that is useful for a design portfolio: **the job-by-job split of who decides what.**

Labels: **[code]**, **[eval]**, **[docs]** (the owner's documents), **[article]**, **[inferred]**.

## 1. Why inbound lead conversation is a good use case for an agent [owner's view, with the checks I can support]
The article's technical-fit questions, answered for this use case [inferred, evidence cited]:
- **Judgment and ambiguity:** visitors phrase the same need many ways, and the right response depends on context (when to hand to a person, what is safe to say at the edge of knowledge). These are the design problem itself [docs: `CASE_STUDY.md` §3].
- **A written policy to steer by:** value constitution, conversation rules R1–R50, trigger catalog, qualification draft [code and docs: `soul.md`, `northstar/CONVERSATION_DESIGN.md`, `trigger_catalog.py`].
- **Checkable output:** a decision trace per turn, 24 candidate invariants, 66 conformance cases [code and docs].
- **Definable:** trigger is a visitor message; done is a correct outcome (`evals/drafts/SUCCESS_METRICS.md` M0, proposed).
- **Why it matters:** the product problem is slow, inconsistent first response and reps spending time on unready leads [docs: `ARD.md` §1]. **Not claimed:** any measured business impact; no production data exists.

Not applied, on purpose: choosing among competing use cases, and commercial thresholds. The use case was chosen by the owner for a portfolio demo; pretending to prioritize it would be staged.

## 2. What kind of agent this is
"Agent" in the article means a system that plans multi-step work across several systems with tools. This product is a **conversational agent**: one decision pipeline per message (extract, trust state, trigger, mode, delivery, reply, trace) [code: `intent-agent-v2/src/orchestrator.py` `run_turn`]. It does not plan across tools. In the portfolio, call it a *conversational agent with deterministic decision rules*, and do not claim agentic orchestration. That is a precision about terms, not a verdict on whether the use case is worth building.

## 3. Job by job: who decides
| # | Job inside a conversation | Who or what does it | Why | Evidence |
|---|---|---|---|---|
| 1 | Decide mode, trigger precedence, what is delivered or held | **Rules (code)** | Deterministic once written; a model here could break a promise (a person was requested) | Delivery matrix fails closed; trigger table fixed [code: `delivery_policy.py`, `trigger_catalog.py`]; policy-layer conformance must be 100% [code: `intent-agent-v2/CLAUDE.md`] |
| 2 | Recognise what the visitor means (human request, frustration at the agent vs. a past vendor, pricing interest, commitment demand) | **A model call classifying into a fixed label set**, rules as the safety net | Wording varies; keyword rules overfit | Original held-out set: rules caught 1 of 14 interventions [eval: `intent-agent-v2/CLAUDE.md`]. Iteration 1 fixed human-request phrasing (new set 4/17 → 14/17); negotiation, commitment and contract phrasing still open [eval: `evals/ITERATIONS.md`] |
| 3 | Decide whether a lead qualifies | **Rules over extracted signals**; uncertain goes to a rep | Criteria are written (`evals/drafts/QUALIFICATION_CRITERIA.md`) | **Not built** [eval: `REPORT_A.md`; `PLAN_BEHAVIOR_LAYER.md` M2]. Thresholds are open decisions |
| 4 | Answer a product question | **Lookup of approved entries**; a person on a miss | An invented claim is the worst error | Rule decided 2026-11-22 [docs]; 15 draft entries, none approved [docs: `northstar/KNOWLEDGE_BASE.md`]; no router in code |
| 5 | Phrase the reply | **Templates today; a model inside a contract plus a validator later** | Wording is a language problem; facts and decisions must not come from the model | Contract, validator, seam tests drafted, no LLM run [docs: `evals/drafts/llm_seam/`]; dev 37/40, held-out 3/12 [eval: `CASE_STUDY.md` log 2026-12-02] |
| 6 | Queue the handoff, set the response target, write the rep's brief | **Rules**, templated brief | Deterministic, auditable | Response targets 15 to 120 minutes by trigger [code: `SLA_MINUTES_BY_TRIGGER`]; brief quality not yet evaluated [docs: `CHATGPT_PLAN_REVIEW.md` G5] |
| 7 | Anything that commits the company: price terms, contract, certifications, dates | **A person** | The business owns commitments | Intervention class always holds [code: `trigger_catalog.py`]; `soul.md` value 4 |

## 4. What this means for the build
1. The model comes after the rules and only for jobs 2 and 5 (owner decision, 2026-11-22 [docs]).
2. The model never sets a trigger, mode, delivery or fit (INV-30 [docs: `evals/drafts/INVARIANTS.md`]).
3. The split is testable: if an LLM beats rules on job 2 *and* the validator holds on job 5, the split is supported; if not, keep rules there. Either result is reportable.

## 5. What would change this
- Tools that write to a CRM or book meetings would add real orchestration and make job 6 worth re-examining.
- Real traffic showing phrasings no fixed label set captures would mean job 2 needs more than classification.
- A company approver disagreeing with job 4 (answer only from approved text) would be a business decision, not a design one.

## 6. Caveats
- Written retroactively; earlier decision records are `PLANNING_LOG.md` and `evals/PLAN_BEHAVIOR_LAYER.md`.
- The job-by-job split is my reading and has not been reviewed by anyone else.
