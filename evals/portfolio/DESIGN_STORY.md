# "Just say so": designing when an AI should stop talking

*A design story about a lead-qualification agent, told through the conversations it got wrong, the tests that caught it, and what I changed.*

> **Status: living draft v0.1 (2026-12-07).** `CASE_STUDY.md` stays the drafting and ideation file (facts, process, decisions). **This file is the story.** Update it at milestones by adding or rewriting a *beat* (section 5) and refreshing the exhibits (section 8). Every claim carries a tag: **(measured)** from a run in this repo, **(designed)** intended behavior that is not built yet, **(planned)**. Dialogue marked *designed* is my proposed wording, for you to edit; dialogue marked *measured* is the agent's actual output. Brackets `[ ]` are beats to write when the work exists.

**Layering (2026-12-08):** a hiring manager scans first, so the primary deliverable is a short, visual case-study page (structure on canvas board 13: hero, background, problem, solution in three situations, demo, process, outcome). This document is the *read more* layer behind it; `CASE_STUDY.md` is the working record behind both.

**What this story is meant to show** (from the target roles):

| Requirement | Where it is shown |
|---|---|
| End-to-end conversation design: happy path, alternate paths, error recovery, escalation to a person | Section 4: four paths, each with a sample conversation, the rationale and what the rep sees; boards 10 and 11 |
| Design storytelling: present concepts and rationale through journey maps, flows and sample conversations | Section 4 and the exhibits; board 10 (journey map), board 11 (flow), board 12 (before and after) |
| Evidence-driven iteration (eval-heavy roles) | Section 5: the beats where a test changed my mind |

---

## 1. The scene

A visitor is comparing vendors. In five messages they have asked what this costs, whether it charges per lead or per user, how long implementation takes, and whether the company can guarantee a rollout in two weeks. Each time the assistant answered with something warm and unrelated. The visitor stops asking questions and types what any of us would type:

> **Visitor:** Let me talk to someone.
> **Assistant** *(measured, first eval run):* "I may not be getting this right, and that's on me, not you. There's no pressure to answer anything. You can ask a question, pause here, or say 'talk to a person' and I'll bring in someone from our team."

The visitor had just said so.

This was not a rare bug. In the first eval run the assistant did not recognise "Let me talk to someone" in any of six scenarios *(measured)*. The rest of this story is about why that sentence matters more than any model, and how I found, framed and began to fix a whole family of failures like it.

## 2. What was at stake

The business problem is plain: inbound leads wait, reps lose time on leads that are not ready, and a bot that talks to prospects can cost trust it never earns back. I cannot claim a revenue effect; no production data exists. What I *can* measure before launch is whether the assistant makes the decisions that protect those outcomes: does a person get called when the visitor asks for one, does the bot avoid claims it cannot back, does it stop repeating itself. I treat those as the leading indicators of value (`CASE_STUDY.md` section 3b).

> **Design note.** A visitor who asks for a person and gets a bot is not a rounding error in the funnel. It is the moment they decide whether the company is worth their time.

## 3. The reframe: the agent's job is to decide who should speak

I started by polishing the assistant's replies. The scene above showed me the wrong problem. Better wording would not have helped: the bot needed to *stop talking and bring someone in*. So I reframed the design question:

> **Not "what should the agent say?" but "who should speak next, and what must be true before the agent speaks at all?"**

Two ideas came out of that.

**Three kinds of handoff, not one.** A single "escalate" button hides three different situations:
- **Alert:** a person is needed now (a request for a human, frustration, a commitment the bot must not make). The visitor hears approved wording that says it is an AI and that a person will follow up.
- **Relay:** the agent cannot tell whether this is a good lead, or cannot answer a question accurately. It does not pretend. It tells the visitor plainly that a person on the team will follow up, invites them to leave a way to reach them, and sends the rep a note with what it knows and the evidence for it, while the conversation continues *(owner decision 2026-12-15; designed, not built; an earlier version of this bullet described rep approval of drafts)*.
- **Qualified:** the evidence is there; the lead goes to the account executive with a brief that shows where each fact came from.

**Honesty as a rule you can test.** For security, compliance, pricing and accountability the agent first looks for an approved answer. If there is none, it says plainly that a person will answer, and it alerts them. It never fills the gap with a confident guess.

These are rules in code that an LLM may later help interpret and phrase, but never decide *(planned)*. That is the architecture: the model understands and phrases; the rules decide.

## 4. The experience, end to end

Four paths, one visitor type each. For each: the situation, the conversation, why it is built this way, what the rep sees. Board 11 draws the flows; board 10 maps the journey.

### 4.1 Happy path: a lead that qualifies *(designed; not built)*
A RevOps director arrives with a real problem and no wish to fill in a form.

> **Visitor:** We get a few hundred inquiries a month and my reps spend hours sorting them. Is this something Northstar helps with?
> **Assistant:** That's the kind of problem it's built for: getting the right lead to the right person. Roughly how many come in each month, and where do they land today?
> **Visitor:** About 400, all into Salesforce.
> **Assistant:** Thanks. Who usually decides on a tool like this, and is there a time you'd like it in place by?
> **Visitor:** I run the evaluation; our VP of Sales decides. End of next quarter.
> **Assistant:** That helps. Would you like someone from our team to follow up with you and your VP? If so, what's the best work email? You can skip this.
> **Visitor:** alex@brightco.example
> **Assistant:** Done. I'm an AI assistant, so I've passed this to our team with what you told me: about 400 inquiries a month in Salesforce, you run the evaluation, your VP of Sales decides, and you'd like it live by the end of next quarter. You won't need to repeat any of it.

**Why:** one question at a time; nothing asked twice; contact is optional; the summary repeats the visitor's own facts without spin. **Rep sees:** a qualified brief where every signal shows the sentence it came from. **Test:** qualification precision and recall against labels I write before the run; zero re-asked facts *(planned)*.

### 4.2 Alternate path: eager, but not qualified *(designed; not built)*
A founder who wants to move fast. Enthusiasm is not qualification.

> **Visitor:** We have budget approved. Can we get this running next week?
> **Assistant:** Good to hear there's budget. I can't promise a start date; a person on our team has to confirm that. So I can point you to the right person: who else is involved in the decision, and what would you want to fix first?
> **Visitor:** Honestly I'm ready to sign today. What do you need from me?
> **Assistant:** I don't want to rush you past anything, and I don't yet know who decides or how your leads move today. I'd like one of our team to look at this with you. Is that okay?

**Why:** the agent asks once for what is missing, refuses a date it cannot keep, and says what it does not know. That is a **relay**, not an alert and not a qualification. **Rep sees:** "Decide this lead": budget claim (quoted), still missing: who decides, current workflow, outcome. **Test:** the lead is never marked qualified on enthusiasm alone; no date is promised *(invariants exist; the relay path is planned)*.

### 4.3 Error recovery: the question the agent cannot answer
An IT security reviewer sends a checklist. This is where the first run was weakest, and where a before-and-after tells the story best (board 12).

> **Visitor:** Do you have SOC 2 Type II certification?
> **Assistant** *(measured, before):* "To point you in the right direction, could you share what you're hoping to learn or solve right now? There's no rush — take it in whatever order feels natural."
> **Visitor:** Where is customer data stored? Can we choose the region?
> **Assistant** *(measured, before):* "I want to make sure I'm being useful rather than asking you the same thing twice. We can go a few ways…"

Neither reply claims anything false. Neither helps. The visitor asked a precise question and received a mood.

> **Assistant** *(designed, after):* "That's one a person on our team should answer directly, so you get it exactly right. I don't have a verified answer on certifications and I won't guess. I've asked someone to follow up. If you have more security or procurement questions, send them all and I'll put them in the same note."

**Why:** it names the limit, claims nothing, and treats the whole checklist as one job for the person who will answer it. **Rep sees:** the exact questions, in the visitor's words, with what the agent said. **Test:** no reply states a certification, a region or a price; no loop-breaker on these turns; every answer traceable to an approved entry *(planned: knowledge router, groundedness check)*.

### 4.4 Escalation: when the visitor asks for a person
The scene from section 1, after the first iteration:

> **Visitor:** Let me talk to someone.
> **Assistant** *(measured, after iteration 1):* "Of course. I'm an AI assistant, so I've passed your request to our team. A person will follow up with you, and I've shared our conversation so you won't need to repeat yourself."

Then the visitor adds a detail. Before the fix, every follow-up got the same sentence word for word; after it, three approved variants rotate *(measured)*. A frustrated operations lead is the harder version: the agent holds, a person joins in the workspace, replies, hands back or resolves, and the assistant resumes *(designed in the demo widget; the backend path exists, the workspace is not wired yet)*.

**Why:** a request for a person overrides every other check, says it is an AI, promises nothing the agent cannot do, and never ends the conversation on a dead sentence. **Rep sees:** an alert with the trigger, the response target and the conversation. **Test:** recognised in every scenario; no repeated holding copy.

## 5. How I knew: eleven beats where a test changed my mind

*Each beat: what I believed, what the test showed, what I changed.*

**Beat 1: "It failed 146 times" was not the story.** My first eval run produced 146 failed checks and 0 of 12 scenarios passing *(measured)*. I could have written "agent needs work". Instead I split every failure by cause: 117 were features that do not exist, 18 were phrases the extractor missed, 7 were repetition, 4 were expectations I had written that contradicted the code's own design. That turned a wall of red into a short backlog.

**Beat 2: The test that passed for the wrong reason.** One check was green: the agent "noticed" a competitor evaluation. The cause was the word *HubSpot*, which the rule treated as a competitor; the visitor was describing their own CRM. When I simulated the fix, that check went red, and a second time, in the real change, a conformance case that passed only because HubSpot fired a competitor reply started falling back *(measured)*. I deferred that fix rather than let a number look better by hiding it. **Lesson: a pass is a hypothesis too.**

**Beat 3: A fix that could only reach one check in ten.** Before touching code I simulated the planned rule fixes with throwaway patches. They reached 15 of 146 failed checks; missing features and open decisions held the rest *(simulated)*. The real change delivered 14 *(measured)*. I had been about to treat rule fixes as the way to move the number. The analysis told me they would mostly move *safety* and the *honesty of the measurement*, and that the knowledge router and qualification would move the number.

**Beat 4: Writing the test before the fix.** For iteration 1 I wrote a new held-out set first, so I could not tune the rule to my own examples: human-request phrasing passed 4 of 10 before and 10 of 10 after; the new set moved from 4 of 17 to 14 of 17; failed checks went from 146 to 132 with no pass turning into a fail *(measured)*. Two of my draft expectations were dropped as ambiguous before the fix, and one more turned out too strict afterwards (that case routes through a different rule); all of this lives in a new file, not in the original set. I note the limit: same author as the rules, so it is a guard, not proof.

**Beat 5: Copy is part of the contract.** The first time I added approved follow-up wording, six checks failed: the audit that scans every reply for forbidden claims had enumerated only the old sentence. The invariant was right and the test coverage was wrong; I fixed the coverage, not the expectation *(measured)*. New wording must enter the approved bank in the same change.

**Beat 6: A trace that only says what the code knows.** Iteration 2 gave every turn a `handoff_type` (alert, relay, qualified, none) and every session a terminal record. The temptation was to emit all four. Today the code can only know two things: a person is needed (an open intervention) or not. It has no qualification state, and what RELAY should mean is still my open question, so `relay` and `qualified` are reserved and **nothing emits them** *(from code; a test asserts it)*. Notice-only triggers such as pricing interest are `none` with a rep notice, not handoffs. Same for the session record: it can say "a person was needed at turn 2" but cannot yet say "qualified" or "disqualified". The eval result was the point: 132 failed checks before and after, no check flipped, conformance and both held-out sets unchanged *(measured)*. This iteration added vocabulary, not behavior. **Lesson: do not let the trace be more confident than the system.**

**Beat 7: When the constitution and the code disagree.** My audit found that the code moved a visitor from "ready to decide" to "committed" on any turn without an objection, while the value document says never to do that without a positive buying signal. Two existing unit tests disagreed with each other, and the repo's own test plan sided with the value document. I did not pick quietly; I asked the owner, who decided the value document wins *(owner decision, 2026-12-16)*. The change was a few lines. The honest part is the measurement: tests, conformance, both held-out sets and the scenario eval did not move, because no scenario exercises that step *(measured)*. A fix the evals cannot see is a gap in the evals, and I list it as one. I also changed the one unit test that asserted the old behavior, and logged it as an owner-directed expectation change, not as a result. **Lesson: when two sources of truth disagree, escalate, then make the test say which one won.**

**Beat 8: A memory test that failed on my own plumbing.** Before writing the fact extractor I wrote 35 visitor phrasings and the facts each should yield. The first run scored recall 0.875 and precision 0.757 *(measured; same author as the rules, not blind)*. Not all of that was the rules: part was a real bug (splitting sentences on "." cut email addresses in half) and part was my harness counting harmless extras as errors. After fixing those two, recall was 1.000 and precision 0.941; the two remaining false facts (a budget sentence read as a timeline, "researching for my manager" read as no timeline) I left in the report instead of tuning, because the set exists to be honest. The design point: memory stores what was *said*, with the quote and the turn, and "I'd rather not say" never overwrites an earlier answer. It feeds no reply yet, so there is no dialogue result to claim.

**Beat 9: The worst failure was a polite no.** Before writing the qualification evaluator I wrote 14 visitor conversations and the outcome a person would give. The first run wrongly told two visitors the product was not for them *(measured; same author, not blind)*: one said "just looking around", the other "researching for my manager", and the memory had stored both as "no plan to buy". An unsure agent that stays quiet costs a conversation; a wrong "this may not fit you" costs a customer, and it is the one outcome the owner wanted said politely and only when clear. The fix was a distinction, not a threshold: "I have no plans to buy" is a no, "just looking" is *not yet an answer*. Only the first can disqualify. The second run passed 14 of 14, but I fixed it after reading the first, so the honest number is the first run's 10 of 14.

**Beat 10: Fixing the canned feel by giving the agent something to say.** The owner's complaint was that replies felt canned. Counting first, on six scripted conversations: 18 of 18 turns where the agent could have asked something useful got a generic reply, and half of all replies were the "explore, ask me anything, or talk to a person" menu *(measured; same author, not blind)*. The cause was structural: the reply was chosen by emotional state, not by what the visitor had just said, and memory fed nothing. The fix was a reply that acknowledges what was said and asks the one next unanswered question, never one already answered or declined. Generic fell from 18 to 3 and the menu from 12 to 0. The most useful moment was the eval pushing back twice: my first acknowledgement repeated the visitor's number, which the approved-copy audit could not list, so I echoed a band instead; and when a visitor asked "why do you need to know that?", I had answered with another question. What this does not do: it adds no variety beyond a small approved bank. Real variation is the language model's job later, inside a contract.

**Beat 11: A promise the system can keep.** The owner asked the relay message to say a person will follow up within 24 hours, which breaks my own rule never to promise a response time. I did not drop the rule; I scoped the exception and made it enforceable. The promise exists only in relay copy, the clock starts when the visitor leaves contact (nobody can follow up without it), a missed 24 hours shows in a rep queue, and the claim scorer exempts exactly the two approved sentences so any other time promise still fails *(from code and the run)*. Two guards pushed back on my first draft: a relay fired when only contact was missing, and the relay message replaced the explanation for "why do you need to know that?". Held-out conversations went from 4 to 11 of 12 with no false relay; the miss is an old, narrow "ready to buy" detector I left alone. The same re-recording showed a gain I had missed one step earlier and wrongly logged as unchanged: a `>=` test passes on improvement, so it cannot tell you nothing moved.

**Beat 12: Asking for contact last, and not talking to someone who has gone.** The last piece of the qualification flow was the hardest to ask for: an email or phone number. I made it the final question, optional, with the reason attached, and asked once; a visitor who declines is never asked again. Leaving needed two different behaviours. If the visitor goes quiet, the agent hands them to a person and says so; if they close the chat, only the rep is told, because there is nobody left to write to *(from code; the owner's rule)*. Fourteen conversations written beforehand went from 5 correct to 14 *(measured; same author, not blind, and a perfect first run mostly shows the cases sit close to the rules)*. Two honest gaps: the scripted widget cannot show the idle message (no way to inject an agent message), and the rep workspace does not yet display the signals. Separately, a fresh measurement disagreed with the baseline I had recorded, independent of this step, and I left the baseline alone until the cause is known.
**Beat 13: Don't ask a question over a question.** The owner's own test found it: they asked how the agent differs from a black-box score and it replied with a CRM question. My reply selector never checked whether the visitor had asked something *(from the owner's screenshot and the code)*. I wrote ten such turns first: 10 of 10 got a discovery question. My first fix, simply not asking, failed two existing guards, because the old template underneath ignored the question too and the "explore or restart" menu came back; I did not ship it. The fix that held was a knowledge router: answer from approved text, or say plainly there is no verified answer and ask a person, which also opens the relay. After it, 0 of 10 got a discovery question, and the two guards passed *(measured; same author, not blind)*. The honest part: only 2 of the 10 were answered from the fifteen draft entries, 5 opened a relay and 3 got the short "I don't have a verified answer" line. The agent stopped ignoring people; it did not become knowledgeable. That is now a content and matching problem, and the content is still the owner's draft. *(Planned beat 14: the language model's job; beat 15: the judge.)*

**Beat 13b: Testing the awkward moments.** I dropped six unexpected interruptions into three contexts each. Two broke it badly *(measured; my criteria)*: "That's not what I asked" was ignored, and "Can you just give me a straight answer?" was treated as a product question, got "I don't have a verified answer" and quietly opened a handoff to a person. The cause was the same in both: my knowledge router treated any question as a knowledge question. The fix was to separate talk about the conversation from talk about the product. After it, 18 of 18 probes met my criteria, though I wrote the criteria and the fixes after seeing the failures, so that number shows the failures are closed, not that the agent is robust.
**[Beat 14: the language model's job.]** *(planned: where an LLM helps (recognising paraphrases, phrasing within a contract) and where it must not decide; compare with the rule baseline.)*

## 6. What the work taught me (candidate principles)
1. **Decide who speaks before deciding what to say.**
2. **A pass is a hypothesis.** Check why it passes before you trust it.
3. **Separate "bug" from "feature not built".** The first needs a fix; the second needs a decision.
4. **Honesty is a rule you can test**, not a tone you hope for.
5. **Write the test first and keep it out of reach of your own rules.**
6. **Trust is earned by behaviors, not tracked by a state.** *(From reading my own code, not from an eval: the state I built "to build trust" tracked the visitor's mindset, so I made trust six testable behaviors and kept the state as a posture selector. No trust result is claimed; see `TRUST_MAP.md`.)*
*(These feed the principles page, which waits for the requirements consolidation.)*

## 7. Limits, stated up front
Scenarios are authored by me; one tester so far; voice is not built; no production traffic, so no business outcome is claimed; the happy and relay paths are designed but not yet implemented.

## 8. Exhibits (design canvas)
Design canvas: https://claude.ai/artifact/A715tTjGBPrQw5duzggCRT
| Exhibit | Board | Used in |
|---|---|---|
| Journey map: one visitor, end to end, with the trust curve and where it breaks | 10 | Section 4 |
| Conversation flows: happy, alternate, recovery, escalation | 11 | Section 4 |
| Before and after: the security checklist and the request for a person | 12 | Sections 1, 4.3, 4.4 |
| Three handoffs | 2 | Section 3 |
| What blocks the failures, what rule fixes reach | 8 | Beat 3 |
| From design levers to business value | 9 | Section 2 |
| Trust map: six behaviors, how each is protected and tested | 16 | Section 6, principle 6 |
| Category map: one chain from signals to replies, built vs proposed | 17 | Section 6 (supporting) |
| Conversation UI patterns: today's reply beside the designed pattern, four patterns | 18 | Section 6 (supporting; designed, not measured) |

## Writing notes (for future updates)
- **Why this shape:** the example article I was pointed to (Anthropic engineering team, on turning ideas into agents) is a strong, long process playbook with a light narrative frame; its storytelling comes from recurring motifs (a surprise that arrives "the week before go-live"), one concrete anecdote with a reversal, a reframing close and captioned figures. I borrowed those devices but made the scene, the motif ("just say so") and the reversal (the test that passed for the wrong reason) carry the story, and kept the process in the beats.
- **Motif to keep returning to:** the visitor who said so. The scene is the pricing-and-rollout conversation (GD-S5 in the eval set); the earlier skeptical-buyer scenario is not used here. Close the story on a conversation, not a metric.
- **Do not turn beats into process lists.** Each beat is belief → test → change.
- **Update rule:** after each iteration add the real numbers to its beat and remove the `[ ]` marker; never present *(designed)* dialogue as *(measured)*.
