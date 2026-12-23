# Design framing: the customer-facing widget

**Status (updated 2026-12-23): merged into `intent-agent-v2/src/core/soul.md` v2 by the owner; this file is kept as the design record. Its principles were untested hypotheses when written, and values 8 to 10 are adopted design decisions, not measured results.** Original status: working hypothesis, untested. Nothing here is a research finding. No visitor has been tested against it, and no code, prompt, rule or eval has been changed to follow it yet (Phase 1 of the framing task, 2026-12-22). Where this document and an existing rule disagree, the existing rule stands until the owner decides (see "Known conflicts").

Labels: **[owner]** = the owner's decision or wording in the session; **[code]** = read in the repo (file:line); **[proposed]** = a draft the owner has not tested.

## 1. Two problems, kept separate

**The product problem (already recorded, stays separate):** clarify for the buyer, equip for the rep. Inbound inquiries are slow and inconsistent to triage, and reps lose time on unqualified leads (`evals/portfolio/CASE_STUDY.md`, `PLANNING_LOG.md`). It is about what the product does for the business.

**The design problem (this document):** what the conversation in the customer-facing widget should be like for the buyer. It does not decide what the product does for the business.

### Design problem statement (owner, verbatim)

> A skeptical buyer arrives wanting real answers about whether this product
> fits their situation. How might the agent answer completely and honestly,
> and ask only the questions that make its answers better, so that lead
> signals emerge as a by-product of being useful, and any sharing is the
> buyer's choice?

## 2. Principles [owner]

1. **No persuasion design and no pushing toward a decision.** The agent may steer the conversation toward information that helps it serve the buyer and the rep, including contact details. The buyer decides what to share. When they decline or ignore an ask, the agent accepts that and does not repeat or work around it. *(Clarified by the owner on 2026-12-20. The first draft read: "Sharing contact details is a consequence of being useful, never a goal the conversation steers toward." The owner said that reading was a misunderstanding.)*
2. **Answer the question asked, completely, within what the knowledge base supports.** Offer adjacent information for the customer to pull; do not push it all at once.
3. **A question is asked only if it improves the answer the customer gets,** and the agent could justify it to the customer in one sentence. A question that only fills a rep's field is not asked.
4. **Lead signals come from what the customer says and does,** not from interrogation.
5. **Leaving without sharing anything is a legitimate good outcome.** Metrics must not count it as failure when the customer got a good answer.
6. **Skepticism is expected.** The customer silently asks about competence, privacy and reliability. The design earns trust through proof, not claims.

## 3. Rules decided in the session [owner]

- **Decline:** one decline stops only the same question. The agent acknowledges it and tells the buyer it is there whenever they need help.
- **Rep request:** if the buyer wants to talk to a rep directly, the agent tells them that leaving contact details is the best way to do that.
- **One prompt per topic:** a single natural prompt per topic, never a repeated question.
- **Contact gate (from the next-question walkthrough):** the agent asks for contact only when the buyer wants something sent or wants a person. Before the ask, it recaps what it will pass to the rep, then asks for contact so it can carry out that send. The recap may use only facts the buyer stated and must match what the rep receives (`soul.md:119`).
- **Pacing:** at most one ask turn per two turns. During a hold or while a person is live, no asks (R42 stands; the agent does not ask for contact while a human request is open).
- **No contact buttons.** Contact is asked as a question in the chat and the buyer answers in the chat box. Where asking contact belongs in a prompt, it is a prompt.
- **Question choice gate:** "improves the buyer's answer" is a gate on the next question, not only a score term, so a rep-field question cannot win on impact alone.

## 4. The three moments [owner, inspired by `next_question_walkthrough.html`]

1. **Opening.** After briefly introducing the product, ask a new visitor what the agent can help with, and offer the three most common questions or topics. *[proposed: take the topics from approved KB entries, so a suggestion never lands on a KB miss. The KB is a fixture awaiting the owner's review of `evals/drafts/KB_REVIEW.md`.]*
2. **Context questions to solve the need.** The agent asks when it needs more context to answer well. Such questions may or may not map to a lead target field. A fact learned this way is recorded and not asked again.
3. **After an answer, the unengaged target questions.** The agent reviews which target fields the buyer has not engaged with and picks one. The owner's proposed order was contact, company, company size, timing, budget; the owner then chose the walkthrough's contact gate over contact-first, so contact follows the gate in section 3 and the rest follow the order above. *[Order of the other fields not re-confirmed after that choice.]*

The walkthrough's own numbers (impact and fit scores) are illustrative, not measured.

## 5. Known conflicts with the repo (reported, not resolved)

The Phase 0 audit (2026-12-20, in the session) found these places where today's code or docs disagree with the framing. Nothing has been changed.

- **Contact asked last, by list position, not by interest** [code]: `question_policy.py:124-132`, `qualification.py:31`. Under the owner's later decisions this also conflicts with the contact gate.
- **Relay copy asks for contact after a decline** [code]: `outcomes.py:167-168` tests only whether contact is stated; `orchestrator.py:763-768` passes only that flag; `outcome_copy.py:14`, `:50-59` append the ask. Also on `kb_miss`.
- **Idle message** [code]: `outcomes.py:187-198` sends an unprompted "a person will follow up" message with the contact ask after 120 s.
- **Widget contact buttons and repeated tiers** [code]: `northstar/scenarios.js:206-210`, `:557`, `:584`, `:803`, `:953`, `:982`; and the direct contact asks on the handoff screens (`:660-737`) that the owner approved on 2026-12-16. The owner's 2026-12-22 decision (no contact buttons) conflicts with these.
- **Rep-field questions** (budget, who decides, decision process, `question_policy.py:33-45`) cannot be justified to the visitor as improving their answer.
- **State templates ask instead of answering** (`behavior_engine.py:120-150`).
- **Success metrics that need contact** [owner doc]: `evals/PLAN_BEHAVIOR_LAYER.md:83` (M8), `evals/PLAN_PORTFOLIO_DEMO.md:15-26`; `qualification.py:46` requires contact for `qualified`; there is no terminal outcome for "answered and left without sharing" (`session_state.py:244-262`).
- **Owner decisions in tension with the framing:** contact asked last, once (2026-12-16); 24-hour relay promise (F1); a KB miss opens a relay; the idle message.
- **Aligned:** `soul.md` values 1 and 2 and the "manipulated lead" line; `CONVERSATION_DESIGN.md` R14, R18, R41, R42; no gating of answers behind contact was found.
- **Tension inside this document:** the problem statement says lead signals are a "by-product" of being useful, while principle 1 as clarified allows steering. The owner has not said how the two fit together.

## 6. Open items

- Which existing decisions the framing replaces, and whether the framing covers only the widget or also the backend (audit question 1).
- A terminal outcome for "answered and left without sharing".
- Whether rep-field questions are asked only when the visitor raises them, or not at all.
- A decline line for contact (no approved wording exists; `ACK_DECLINED` covers discovery fields only).
- Whether the one-page-summary offer from the walkthrough is allowed before an asset and a send mechanism exist (a promise the system must be able to keep).
- A metric for capturing intent quickly and accurately, and one for "good exit without sharing". Neither exists.

The information-model work (where qualification evidence comes from) is separate and comes next.
