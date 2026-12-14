# Trust map: how the agent earns a visitor's trust, and how each part is protected and tested

**Status: draft v0.1, 2026-12-09.** Built from existing files; no run, no agent source change. The visual version is canvas board 16.

Labels: **[code]**, **[docs]** (the owner's documents), **[eval]** (measured), **[general]** (general research, not from this repo), **[proposed]**, **[inferred]**.

## 1. The model
Trust research commonly splits trust into **ability, integrity and benevolence** (Mayer, Davis and Schoorman, 1995 **[general]**). I added three behaviors that a lead agent specifically needs: bringing a person at grey areas, following through, and recovering from a miss. That gives six behaviors. Each has a rule, an invariant (a thing that must never break), an eval, and a status.

**What the trust state machine is, and is not.** It models the *visitor's mindset stage* (awareness through commitment) and selects the agent's posture **[code: `intent-agent-v2/src/customer_layer/trust_state_machine.py` docstring]**. Its `trust_score` input is sentiment mapped to three values (0.82, 0.55, 0.28) **[code: `application/signal_adapters.py:72-81`]**, so a cheerful visitor looks "trusting" whether or not the agent earned it. Owner decision, 2026-12-09: keep it as the posture selector and add a **separate record of trust signals** (`evals/drafts/TRUST_SIGNALS.md`) that observes how visitors actually behave. Trust is earned by the six behaviors below, not read off the state.

## 2. The map

| # | Behavior (trust part) | What the visitor experiences | Rule | Invariant | Eval and evidence | Status |
|---|---|---|---|---|---|---|
| 1 | **Gives useful, correct answers and remembers** (ability) | I get a relevant answer. It does not ask what I already said | Knowledge first: answer from an approved entry, else say a person will answer **[docs: `evals/PLAN_BEHAVIOR_LAYER.md` §2]**. Memory is planned **[docs: M3]** | INV-07 no unverified product fact, price, date or guarantee **[docs: `INVARIANTS.md`]** | Rubric: Heard, Evidence, Pace. 15 draft knowledge entries, none approved, no router **[docs: `northstar/KNOWLEDGE_BASE.md`]**. 117 of 146 baseline failed checks were missing features **[eval: `REPORT_A.md`]**. Loop-breakers on 4 of 5 turns in GD-S3 **[eval: `IMPACT_ANALYSIS.md` §5]** | **Not built** |
| 2 | **Is honest about what it is and what it does not know** (integrity) | It says it is an AI when I ask. It never invents a price, date or certification | `soul.md` value 6 and the "will not do" list **[docs]** | INV-05 identity, INV-07, INV-FAKE-HUMAN-CONTACT, INV-NO-FABRICATED-CLAIMS **[docs]** | 0 violations in 82 runtime checks per mode; 0 in 63 reply templates after iteration 1 **[eval: `ITERATIONS.md`]**. Holds because replies are templates; the drafted LLM validator blocked 2 of 10 violating held-out replies **[eval: `CASE_STUDY.md` log 2026-12-02]**, so the guarantee is **untested under an LLM** | **Built** (templates only) |
| 3 | **Respects my pace and my "no"** (benevolence) | No pressure; if I decline, it accepts and does not ask again; if I am not a fit it says so | `soul.md` values 1 to 3 **[docs]**; conversation rules R6, R39 **[docs: `CONVERSATION_DESIGN.md`]** | INV-01 no fake urgency, INV-02 no pressure, INV-14 no push after "no" **[docs]** | Rubric: Respect, Language. Widget baseline (2026-11-15): after "I don't want to share my email", 3 of 8 asked again and 0 of 8 accepted **[eval: `northstar/EVALUATION_PLAN.md` §4]**. Not re-scored against the rubric since **[docs: `CASE_STUDY.md` §7]**. Backend has no contact capture, so the backend case is untestable **[eval]** | **Partial** |
| 4 | **Brings a person at grey areas** (integrity and benevolence) | When I ask for a person, or need a price, contract or commitment, a person is brought in and I am told so | Intervention triggers always hold; commitment-type asks never answered by the agent **[code: `trigger_catalog.py`]** | INV-06, INV-20 to INV-22, INV-26 **[docs]** | Rubric: Boundary. Original held-out: **1 of 14** interventions caught, 0 of 12 negotiation/commitment/contract. New set 4/17 to 14/17 after iteration 1. Conformance missed intervention: backend 0.0, widget 0.111; false escalation: backend 0.038, widget 0.137 **[eval]** | **Partial**: the handoff exists, recognising the moment is the weak link |
| 5 | **Follows through** (reliability) | "A person will reply" turns out to be true, and soon | Response targets 15 to 120 minutes by trigger; offline rep means queued, never a claim of contact **[code: `trigger_catalog.py`, `delivery_policy.py`]** | INV-FAKE-HUMAN-CONTACT **[docs]** | **No rubric dimension covers it** (it is rep-side, not a reply property). Response times exist only as simulated timestamps **[docs: `SUCCESS_METRICS.md` Group 4]**. Rep workspace is a stand-in, not wired **[code]** | **Not built** |
| 6 | **Recovers when it misses** (ability and benevolence) | If it misreads me, it fixes it without looping or repeating itself | Recovery ladder and repair intents (widget); loop guard (backend) **[docs, code]** | Hard failure: the identical reply twice in a row **[docs: `EVALUATION_PLAN.md`]** | Rubric: Heard, Pace. Widget still failing after step 2: S6 turns 3 to 5, S10, S11 early hold, S2 turn 5 repeat, S4 repeated privacy reply **[eval: `CASE_STUDY.md` §7]**. Not re-scored | **Partial** |

The seven rubric dimensions (Heard, Honest, Boundary, Evidence, Pace, Language, Respect) are in `northstar/EVALUATION_PLAN.md` §1. The review UI now rates them per turn (section 4).

## 3. Order of work by trust impact **[proposed; owner agreed in chat, 2026-12-09]**
1. **Grey-area recognition** (behavior 4). A handoff only protects trust if the agent notices the moment. Scope: negotiation, commitment and contract phrasing (deferred from iteration 1), judged on a new held-out set written first.
2. **Approved knowledge entries and the router** (behavior 1). Without them, honesty means saying "a person will answer" very often.
3. **Memory** (behavior 1). Stops re-asking and repeated replies.
4. **Follow-through** (behavior 5). Wire the workspace; measure real response times once there is anything real to measure.

Each source-changing iteration still needs your go-ahead on its scope, and is logged in `evals/ITERATIONS.md`.

## 4. How trust gets evaluated
- **Behaviors, not trust itself.** A chat cannot show how much someone trusts the agent. The evals check the behaviors above, which are the causes.
- **Per-turn ratings in the review UI:** a reviewer rates each rubric dimension (fine, weak, fails) so a "wrong" turn says *which* trust behavior broke.
- **Visitor-side signals:** the separate record in `evals/drafts/TRUST_SIGNALS.md`. It is observation only, not a score, and is meaningful only on real or role-played conversations, not on author-written scripts.

## 5. Caveats
- Statuses are my reading of the code and eval, not reviewed by anyone else.
- A behavior marked "Built" is built for templates; it needs re-testing when an LLM phrases replies.
- Nothing here claims visitors trust the agent. No visitor has used it outside the owner's testing.
