# Tasks

## Active
- [ ] **Choose the first iteration to make behavior reflect soul v2** (`evals/drafts/SOUL_V2_TRACE.md`; suggested: decline fix in relay copy and idle message), and the open items there (rep-field questions, decline/recap wording, widget scope)
- [ ] **Confirm the brand spelling** on board 18 ("Leadwise", as on `main`, vs "Leadwize" as typed) and approve patterns 5 and 6 (welcome and first answer)
- [ ] **Confirm the scan-first page structure (board 13)**, then record the widget conversation (60 to 90 s, workspace beside it) and approve the hero headline
- [ ] **Review `DESIGN_STORY.md`:** edit the *designed* dialogues to your wording, confirm the opening scene, and tell me which beats to write next
- [ ] **Case study 3b: confirm the business metrics and add any real business context** (target customer numbers, response targets, rep capacity); fill the bracketed after-numbers when iteration 1 runs
- [ ] **Choose how the widget shows behavior design** (owner direction 2026-12-01): A) behavior-rule scorecard from existing replay + conformance, no source change; B) add a per-turn decision trace to the widget (change in `leadwise/`, needs go-ahead); C) wire widget to the backend (larger, later)
- [ ] **Merge the widget PR into `main`** (owner go-ahead; `main` deploys to GitHub Pages) and re-create the Vercel project from `main`
- [ ] Decide the long-term home of this branch (case-study branch that never merges), and whether `northstar/` paths in the docs should be renamed to `leadwise/`
- [ ] **Review `evals/drafts/llm_seam/LLM_CONTRACT.md` open questions 1–6**, then give go-ahead (or not) to move the validator and gate into `intent-agent-v2/`
- [ ] **Review `evals/drafts/llm_seam/SYSTEM_PROMPT_V1_CORE.md` questions 1–5** (voice, bubbles, language, persona block, versioning)
- [ ] Add your own held-out phrasings to `evals/drafts/llm_seam/seam_heldout.json` (current set is not blind)
- [ ] **Confirm personas A–F and give wording for A and F** (`evals/PLAN_V3_PERSONAS.md` P1)
- [ ] **Read `evals/IMPACT_ANALYSIS.md`, then decide iteration 1 scope** (new held-out items; whether negotiation/commitment/contract rules are in; which decisions in section 0 to resolve first)
- [x] 2026-12-15 Answered Q-H1 to Q-H4, Q-K1, Q-K3, Q-Q1 to Q-Q3, Q-S1, Q-P2 (recorded in `evals/PLAN_BEHAVIOR_LAYER.md` 6.1)
- [x] 2026-12-16 Confirmed (see plan 6.1): 24h relay scope, F7 not yet, C3 false positive, C4 as applied, F-d soul wins (implemented)
- [ ] **Still to confirm from 2026-12-16 (F7 volume chips and 24h target were recommended, not yet confirmed)** (`evals/PLAN_BEHAVIOR_LAYER.md` 6.1): scope of the 24-hour relay promise (amends R32), F7 chips, whether trust state is also renamed, what C3 'research results' means, F-d (soul vs code on COMMITMENT). Owner to supply later: Q-K2 KB approval, accountability wording, Q-P1 basic pricing
- [ ] Send more job postings; refine `evals/JD_REQUIREMENTS_CONSOLIDATED.md`
- [ ] Review the first draft of `evals/portfolio/CASE_STUDY.md` and fill the [your input] placeholders

- [ ] **Review `evals/portfolio/AGENT_FIT_AND_MODEL_ROLE.md` and `ARD.md`**: correct anything wrong, fill the [owner input needed] items (current-state workflow, privacy), and decide whether to link them from the case study
- [ ] **Acceptance criteria page:** I will draft it once you decide Q-A3 and Q-A4 (and Q4, Q5, Q12); I propose defaults for each if you want them
- [ ] **Answer category questions C1 to C5** in `evals/drafts/CATEGORY_MAP.md` (accountability, security trigger vs content, decision trigger, naming, content grouping)
- [ ] **Go-ahead for the next iteration (trust order):** confirm scope of iteration "grey-area recognition" (negotiation, commitment, contract phrasing; new held-out set first). Then decide T1 to T4 in `evals/drafts/TRUST_SIGNALS.md` before that spec is built
- [ ] **Check board 15 with someone who runs inbound:** correct steps 5 to 8 and the roles, so the current-state workflow stops being generic (closes `ARD.md` §2 gap)
- [ ] **Try the review UI** (`evals/review_ui/review.html`, or the private artifact page): label a few turns, tell me what is missing; then decide Q-A2 (who else reviews)
- [ ] **Review `evals/drafts/ANTHROPIC_PROCESS_REVIEW.md`**: answer Q-A1 (SME review UI as next deliverable?), Q-A2 (independent reviewers?), Q-A3 (which error is worse?), Q-A4 (sign acceptance criteria before iteration 2?)
- [ ] **Review `evals/drafts/CHATGPT_PLAN_REVIEW.md`**: answer Q-R1 (dashboard as next deliverable?), Q-R2 (is a CRM record an input?), Q-R3 (rep-brief quality in scope?), and approve or edit the promotion rule (section 8)

## Milestones (update the case study at each)
- [x] 2026-12-09 Trust map (canvas board 16), trust-signals spec, trust ratings in the review UI, case study section 5b
- [x] 2026-12-09 Category map (canvas board 17, `evals/drafts/CATEGORY_MAP.md`): categories and relationships drafted from MAPPING.md and code
- [x] 2026-12-10 Conversation UI patterns (canvas board 18): knowledge answer, pricing basic/custom, clarifying question, honest "I can't answer that"
- [x] 2026-12-11 Details-collection pattern and timing strip added to board 18 (merged with first-visit and first-answer rows)
- [ ] **Decide Q-P2** (inline card, R18 vs R42, chip ranges, reply-time target, prefill from memory)
- [ ] **Decide Q-P1 (basic pricing):** supply and approve the basic pricing facts and say what counts as basic vs custom; the pricing pattern shows placeholders until then
- [ ] Choose real answer-chip ranges for the clarifying question (board 18 uses examples) and a reply-time target for the "person online" variant
- [x] 2026-12-09 End-to-end workflow map, canvas board 15 (steps 6 to 8 generic, not observed)
- [x] 2026-12-08 Use-case fit and model-role note, and ARD, drafted (`evals/portfolio/`), retroactive and labelled
- [x] 2026-12-08 Canvas board 14 (process review) and first version of the SME review UI (`evals/review_ui/`)
- [x] 2026-12-08 Anthropic agent-build article reviewed against our process; designer ownership map (`evals/drafts/ANTHROPIC_PROCESS_REVIEW.md`)
- [x] 2026-12-08 Boards 1, 3, 8, 9 refreshed with iteration 1 numbers; scan-first page wireframe (board 13)
- [x] 2026-12-07 `evals/portfolio/DESIGN_STORY.md` drafted with journey map, flows and before/after boards (10 to 12)
- [x] 2026-12-07 Case study reframed: product problem vs design problem, business-value metric tree (section 3b)
- [x] 2026-12-01 Widget replay re-run on `main`: identical to 2026-11-17 apart from brand name (`evals/widget/replay-main-2026-12-01.md`)
- [x] 2026-12-01 Widget work ported onto `main`'s `leadwise/` folder (branch `claude/widget-conversation-quality`, 43/43 tests); case study, tasks and `evals/` stay off `main` by owner decision
- [x] 2026-11-18 Failure list from owner testing; eval audit drafts (`evals/drafts/`)
- [x] 2026-11-19 Config A eval run: 146 failed checks classified (`evals/REPORT_A.md`)
- [x] 2026-11-22 Handoff model, knowledge-first rule, demo and persona plans
- [x] 2026-12-01 Impact analysis: rule fixes reach 15 of 146 failed checks (simulated)
- [x] 2026-12-03 ChatGPT eval-plan review compared with ours: 6 gaps, seed cases, no run (`evals/drafts/CHATGPT_PLAN_REVIEW.md`)
- [x] 2026-12-02 Code↔LLM contract, response validator, interpretation gate and seam tests drafted, no LLM (`evals/drafts/llm_seam/`)
- [x] 2026-11-23 Consolidated requirements from three postings; case study drafted
- [x] 2026-12-02 Iteration 1: rule fixes, re-run, log (132 failed checks from 146; competitor/HubSpot part deferred, see `evals/ITERATIONS.md`)
- [x] 2026-12-15 Iteration 2: handoff_type and terminal outcome in trace (no pass-rate change; `relay`/`qualified` reserved, not emitted)
- [ ] Iteration 3: memory + qualification spine (qualified and relay paths)
  - [x] 2026-12-16 step 1 memory and signal fields (335 tests; held-out facts recall 1.000, precision 0.941)
  - [x] 2026-12-16 step 2 evaluator (343 tests; held-out run 1 10/14 with 2 wrongful disqualifications, fixed; run 2 14/14 not independent)
  - [x] 2026-12-16 step 2b reply selector (generic 18->3, loop menu 12->0, config A 132->128, 0 regress; 349 tests)
  - [x] 2026-12-16 design canvas refreshed (board 19 Iteration log; Evidence subtitle). Timeline board still has no December phase
  - [x] 2026-12-16 owner approved the question copy and confirmed the 2 isolated loop-guard tests
  - [x] 2026-12-16 step 3 relay/qualified/disqualified + 24h flag (358 tests; held-out 4 -> 11 of 12; config A 128, 0 flips; conformance baseline re-recorded)
  - [ ] owner: approve outcome copy (`outcome_copy.py`); confirm the replaced iteration-2 test and the claim-scorer exemption for the two relay sentences
  - [ ] ready-to-buy detector is narrow (O-READY miss): extend with a new held-out first? needs owner go-ahead
  - [x] 2026-12-16 step 4 contact question + `/session-event` + widget `leave.js` (364 tests; held-out 5 -> 14 of 14; widget 49/49; config A unchanged)
  - [x] 2026-12-16 backend-connected widget mode (`?backend=URL`; 54/54 widget tests; e2e run clean)
  - [ ] F-b: naming HubSpot skips the selector (seen live) -> candidate fix, needs owner go-ahead
  - [x] 2026-12-16 scripted handoff asks for contact directly (captureContact; 55/55 widget tests)
  - [x] 2026-12-16 owner approved direct-contact handoff copy and the 2 changed widget tests
  - [ ] owner: `main` still has the old `web/` widget with the cue lines and "simulated" wording
  - [ ] owner: approve contact question, idle copy; confirm the replaced contact test
  - [ ] investigate recorded conformance baseline (0.45) vs fresh run (0.636) before re-recording
  - [ ] Q-P2b (ask how to reach them on a human request: alert copy, owner); workspace display of widget signals; widget display of staged idle message
  - [ ] eval mapping for new facts
- [x] 2026-12-16 Iteration 4a: knowledge router + question guard, fixture KB (370 tests; question held-out 10 -> 0 asked; only 2 of 10 answered)
  - [x] 2026-12-16 qualitative assessment (13/27 pass; ceiling estimate ~21 with rules)
  - [x] 2026-12-16 router gap fixed (held-out 2 -> 10 of 10); six interruptions tested (11 -> 18 of 18, my criteria); repair module (372 tests)
  - [x] 2026-12-16 owner approved the repair copy and the pricing-depends-on-scope sentence (added)
  - [x] 2026-12-16 canvas board 19 updated (iteration 4b); KB review sheet `evals/drafts/KB_REVIEW.md` (22 entries) for the owner
  - [ ] owner: reviewing the KB entries
  - [ ] Q-P2b (ask how to reach them on a human request)
  - [ ] owner: decide human-hold exit (D2), fit-mismatch criteria beyond region/budget, pricing-scope wording; reconcile S3 expected terminal with the disqualification rule
  - [ ] owner: approve/extend KB entries (K01-K15 are draft) and the kb_miss wording; decide whether one miss should relay
  - [ ] KB coverage: near-miss questions become relays; widen matching only with a new held-out first
  - [ ] R25: answer then optional related question
- [ ] Iteration 4b: KB content approval, matching quality
- [x] 2026-12-14 System prompt v1 stable core drafted, no LLM (`evals/drafts/llm_seam/SYSTEM_PROMPT_V1_CORE.md`)
- [ ] Iteration 5: LLM-as-a-judge run on config A replies
- [ ] Iterations 6–7: LLM extraction and phrasing prototypes (after rules)
- [ ] Principles page (after requirements consolidation is final)

- [ ] **Decide the deferred part of iteration 1:** HubSpot/"we use" as competitor cue (needs a reply selector) and whether Salesforce counts as a competitor; also whether iteration 1 should now cover negotiation/commitment/contract phrasing (original held-out 9/22)
- [ ] **Go-ahead and answers for iterations 2–4** (Q-H1 to Q-H4, Q-K1 to Q-K3, Q-Q1, Q-Q2 in `evals/PLAN_BEHAVIOR_LAYER.md`)

- [ ] **Decision (owner, 2026-12-15) in effect: finish rules and missing features before prompts or LLM.** Next unblocked step needs answers to Q-H1, Q-Q1, Q-Q2 (iteration 3) and Q-K1 plus approved KB entries (iteration 4); also open: who may judge trust state and qualification (LLM proposes vs code decides)

## Waiting on
- [ ] Model API key and network access (needed for iteration 5 onward)
- [ ] Owner-approved knowledge-base entries (`northstar/KNOWLEDGE_BASE.md` drafts)

## Someday
- [ ] Role-play study with 3–5 participants who did not write the scenarios
- [ ] Voice transfer slide

## Done
- [x] Northstar widget conversation-quality work, PR #9 (open)
