# Agent Requirement Document (ARD): Northstar lead-qualification agent

**Status: draft v0.1, compiled retroactively on 2026-12-08.** I compiled this from existing records after building began; it is not a plan that preceded the work. The format follows step 02 of Anthropic's article ["How Anthropic's engineers turn ideas into AI agents"](https://claude.com/resources/articles/how-anthropics-engineers-turn-ideas-into-ai-agents), which names seven sections. The article also says to start the document early and let its gaps set the agenda [article, paraphrased]; the **gaps are listed in section 8** and are part of the value of this file.

No new facts were added. Every statement cites where it came from. Labels: **[code]**, **[docs]** (the owner's documents), **[eval]** (measured), **[article]**, **[proposed]** (mine, for the owner to accept), **[owner input needed]**.

Companion drafts: `evals/portfolio/AGENT_FIT_AND_MODEL_ROLE.md` (why this use case, and where a model fits). The acceptance criteria are **not yet written**; section 5 states what is known and what is open.

---

## 1. Business problem and impact
- **Problem [docs: `PLANNING_LOG.md`, "Intelligent Intake & Decision Routing"; `CASE_STUDY.md` §2]:** inbound inquiries are triaged slowly and inconsistently; reps lose time on unqualified leads; a first conversation must be fast and honest.
- **Who feels it [docs: `northstar/ICP_DRAFT.md`]:** marketing and revenue leaders at smaller teams with heavy inbound (EMEA and the Americas; "AMS" read as Americas, unconfirmed). Northstar is an API product that integrates with any CRM and also sells to partners.
- **Impact, stated carefully:** slow lead response is widely reported, but the sources found are vendor- or agency-authored and none is independent; the draft ICP says not to present them as a result Northstar delivers [docs: `ICP_DRAFT.md` §2.1]. **No production data exists. No business impact is claimed** [docs: `CASE_STUDY.md` §3b, "not claimed" tier].
- **Business metrics, baselined or not [docs: `CASE_STUDY.md` §3b]:** speed to a person for a ready lead; qualified-lead yield; no harm to trust; conversations that do not dead-end. Only the eval proxies have baselines (section 5). The production measures are hypotheses.

## 2. Current-state workflow
**Gap [owner input needed].** There is no documented description of how a team handles an inbound inquiry today: who reads it, in what tool, how long it takes, what a rep decides. The ICP draft describes the *customer's* pain in general terms; it does not observe a real workflow. The article asks for deep-dive sessions that capture each step, system and baseline (volume, cycle time, error rate) [article].
**Proposed (to close it):** a one-page current-state map built from one or two conversations with someone who runs inbound triage (not the owner alone), written at the same level of detail as the target state in section 3, so the two can be compared side by side.

## 3. Proposed agent scope

### In scope [docs and code]
- **First-contact conversation** on a website widget: understand the visitor, answer from approved knowledge, ask for missing information without re-asking (memory is planned) [docs: `PLAN_BEHAVIOR_LAYER.md`, `northstar/CONVERSATION_DESIGN.md`].
- **Trigger detection** and a **fixed precedence**: intervention (human request, frustration at the agent, commitment demand, pricing negotiation, contract or legal ask), attention (strong buying signal, pricing interest), context (competitor, stakeholder) [code: `intent-agent-v2/src/domain/trigger_catalog.py`].
- **Three handoff types** [docs, decided 2026-11-22: `PLAN_BEHAVIOR_LAYER.md` §1]: `alert` (a person is needed now), `relay` (the agent cannot tell whether the lead qualifies; a rep decides), `qualified` (hand to an account executive). `alert` exists in code; `relay` as "uncertain qualification" and `qualified` do not.
- **Honest limits:** if no approved answer exists, say a person will answer and alert [docs: knowledge-first rule].
- **Rep-facing output:** a brief and an alert with response targets of 15 to 120 minutes by trigger [code: `trigger_catalog.py`].

### Out of scope (for now)
- Any answer on price terms, contracts, certifications or dates (always a person) [code: intervention class; docs: `INVARIANTS.md` INV-26].
- Voice, outbound outreach, scheduling, CRM writes (not built).
- An LLM: **after** the rules, by owner decision (2026-11-22) [docs: root `CLAUDE.md`].

### Where the agent sits in the process [proposed, target state]
Visitor → agent conversation → (answer | ask | hold with approved copy) → handoff to a rep with a brief → rep decides, replies or approves. The agent never decides a commitment; a person does. Flows and journey are on canvas boards 10 and 11 and in `evals/portfolio/DESIGN_STORY.md`.

### Why an agent, and where a model fits
See `evals/portfolio/AGENT_FIT_AND_MODEL_ROLE.md`. Short version: decisions are plain code; a model is appropriate only for recognising paraphrased meaning and for phrasing within a contract.

## 4. Guardrails and human review

| Guardrail | Where it lives | Status |
|---|---|---|
| Value constitution (seven values: trust before conversion, no pressure, dignity, human trust moments, force multiplier, honest about being an AI, memory as responsibility) | `intent-agent-v2/src/core/soul.md` [code] | Exists |
| Invariants that must hold on every turn (24 candidates, from `soul.md` and code) | `evals/drafts/INVARIANTS.md` [docs] | **Draft, unsigned** |
| Delivery matrix that fails closed: autonomous → delivered; alert or open intervention → approved holding copy only; shadow → rep suggestion; relay → pending approval; unknown mode → blocked | `src/collaboration/delivery_policy.py` [code] | Exists |
| Holding copy is static, never generated | `src/customer_layer/holding_responses.py` [code] | Exists |
| Human request is always honoured; offline rep → queued, never a claim of contact | `soul.md` value 4; INV-FAKE-HUMAN-CONTACT [docs] | Exists, tested |
| LLM may only interpret into a frozen label set or phrase inside a contract; a validator checks | `intent-agent-v2/CLAUDE.md` [code] | Contract and validator drafted; no LLM |

**Where a person reviews [code and docs]:** every intervention-class trigger; every uncertain qualification (`relay`, planned); every knowledge miss on commitment-type topics; and the rep approval step in relay mode (`/rep/approve`). **Overriding:** reps can approve, reply, hand back, resolve or close in the demo workspace [docs: `PLANNING_LOG.md` 2026-11-17].

## 5. Evaluation and success criteria

### What exists
- Mapping, runner and classified report on six golden scenarios (config A, rules and templates). Baseline: 146 failed checks, of which 117 are missing features, 18 extraction misses, 7 repetition, 4 bad expectation; no invariant violation in 82 runtime checks per mode [eval: `evals/REPORT_A.md`].
- Iteration 1 (rule fixes): 146 → 132 failed checks; 14 flips, no pass turned to fail; new held-out set 4/17 → 14/17; original held-out unchanged at 9/22 [eval: `evals/ITERATIONS.md`].
- Conformance across widget and backend on one taxonomy (66 cases): route accuracy widget 0.745, backend 0.447; false escalation 0.137 vs. 0.038; missed intervention 0.111 vs. 0.0 [eval: `evals/widget/conformance-2026-12-01.md`].
- Tests: 323 pass, 2 expected failures [code: `intent-agent-v2/CLAUDE.md`].

### What is open (the article asks for these to be agreed and locked before building)
- **Acceptance criteria are not written or signed.** Proposed metrics and thresholds exist but are marked proposed [docs: `evals/drafts/SUCCESS_METRICS.md`]. Needs: a critical-error list, tiered targets, and who approves. **[owner input needed: Q4, Q5, Q12; Q-A3, Q-A4 in `evals/drafts/ANTHROPIC_PROCESS_REVIEW.md`]**
- **Qualification ground truth** is blocked on the definition of "qualified" (Q4) and on outcome data (Q5) [docs: `evals/drafts/EVAL_SPEC.md` §8].
- **Independent review:** all cases are author-written, and held-out sets are not blind. See `evals/review_ui/` for the review tool and the plan for outside reviewers [docs: `ANTHROPIC_PROCESS_REVIEW.md`].

## 6. Security and governance
- **Today [code: `intent-agent-v2/CLAUDE.md`]:** the backend takes only the lead id and message from the visitor; rep endpoints need a token and fail closed (503) without one; interpretation failures are handled; the loop guard breaks repeats.
- **Before any public hosted demo [code]:** durable storage, per-lead locking, a restricted CORS policy (currently open), rate limits, protection against session or lead id spoofing.
- **Content governance:** knowledge-base entries must be approved by the owner before the agent may state them; currently 15 drafts, none approved [docs: `northstar/KNOWLEDGE_BASE.md`; open question Q-K2].
- **Data:** only synthetic or author-written conversations are used; no real customer data [inferred, from the eval inputs].
- **Not addressed:** privacy policy wording, retention, regulatory review. **[owner input needed]**

## 7. Roles, risks, timeline

### Roles [docs: `CASE_STUDY.md` §4]
The owner is the decision-maker, the subject-matter reviewer, the designer and the author of the rules; Claude Code is the implementation and analysis partner. There is **no independent SME or approver**, which the article names as the main source of delay in enterprise work [article]. For a portfolio this is a limit to state, not hide.

### Risks
| Risk | Why it matters | Mitigation or status |
|---|---|---|
| Unsigned acceptance criteria | The bar can move after results, so "meets the bar" cannot be claimed | Write and sign before iteration 2 (proposed) |
| Author-written, not blind, test cases | Tuning to cases that the same author wrote | New held-out sets before each fix; independent reviewers (planned) |
| Vendor-authored evidence for the business case | Overclaiming value | "Not claimed" tier; no impact stated |
| Widget and backend are separate implementations | The prototype people react to is not the system under eval | Conformance suite compares them on one taxonomy |
| Open product decisions (Q-H1 to Q-H4, Q-K1 to Q-K3, Q-Q1 to Q-Q3) | Block relay, qualified handoff and knowledge router | Recorded in `evals/PLAN_BEHAVIOR_LAYER.md`; owner decides |
| An LLM added before the validator and rules hold | Could break a promise to the visitor | LLM gate in `intent-agent-v2/CLAUDE.md` |

### Timeline
- **Done [docs: `TASKS.md` milestones]:** widget conversation quality (2026-11-12 to 17); audit and failure list (11-18); config A baseline (11-19); handoff and knowledge-first plans (11-22); impact analysis (12-01); contract and validator drafts (12-02); iteration 1 (12-02); ChatGPT plan review (12-03); design story and case-study framing (12-07); process review and review UI (12-08).
- **Planned, not dated [docs: `evals/ITERATIONS.md`]:** iteration 2 (handoff type and outcome in trace), 3 (memory and qualification), 4 (knowledge router), 5 (LLM judge, needs an API key), 6 and 7 (LLM extraction and phrasing, after the rules).
- **Waiting on [docs: `TASKS.md`]:** a model API key; owner-approved knowledge-base entries.

## 8. Gaps this draft exposes (the agenda)
1. A documented current-state workflow, with real baseline numbers (section 2).
2. Signed acceptance criteria (section 5).
3. The definition of "qualified" and outcome data (section 5).
4. An independent reviewer or approver (sections 5 and 7).
5. Approved knowledge-base entries (section 6).
6. Privacy and retention decisions (section 6).

## 9. Caveats
- Compiled from existing files. Where two records disagreed I cited the later one and did not resolve it (for example, the older and newer test counts in the repo notes).
- Nothing in this file has been reviewed by anyone but the owner's assistant; a reviewer should treat sections 2, 5 and 6 as incomplete.
