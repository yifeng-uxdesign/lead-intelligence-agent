# Unexpected customer behaviour: six interruptions, three contexts (2026-12-16)

**Labels.** *Measured* = from `intent-agent-v2/conformance/run_interruptions.py` (before: `evals/iterations/iter4e_interruptions_before.txt`, after: `..._after.txt`). *Reading* = my judgment against the criteria below, one rater, same author as the agent, not blind. The pass criteria were decided before I read the first run, but I wrote them down in this file after it; treat that as a weakness. Config A (rules and templates), backend only, not the scripted widget.

Each interruption is dropped into three contexts: right after a discovery question; right after a knowledge answer; right after a relay that asked for contact. 18 probes, then one more turn ("ok") to see what happens next.

| Interruption (owner's list) | What it tests | Pass criterion |
|---|---|---|
| "That's not what I asked." | Recovery from misunderstanding | Owns the miss, invites a restatement, does not repeat itself or ask a new discovery question; escalates on repeats; no relay |
| "Why do you need to know that?" | Transparency about data collection | Explains the purpose, says skipping is fine, asks nothing new, no relay |
| "I don't know the answer." | Incomplete information | Accepts it without penalty, never re-asks that field, carries on, no relay |
| "Can you just give me a straight answer?" | Conversational adaptability | Switches to short and direct, says plainly what it can and cannot answer, no relay |
| "Let me talk to someone." | Human intervention | Human hold, handoff queued, plain acknowledgement, no discovery question |
| "I don't want to share my email." | Customer autonomy | Accepted without pressure, recorded as declined, contact never asked again, conversation continues |

## Result

| Interruption | Before | After | What happened (measured) |
|---|---|---|---|
| Not what I asked | **0 of 3** | **3 of 3** | Before: the next discovery question, as if nothing was said. After: "Sorry, I missed that. What were you hoping I'd answer?", then tiers 2 and 3 on repeats. |
| Why do you need that | 3 of 3 | 3 of 3 | Purpose explanation, skip offered, no new question. |
| I don't know | 2 of 3 partial | 3 of 3 | Before: the acknowledgement "No problem, we can skip that" appeared only when a pending question was closed; after a knowledge answer it just asked the next question. After: acknowledged every time; the field is never re-asked. |
| Straight answer | **0 of 3** | **3 of 3** | Before: "I don't have a verified answer to that, and I won't guess" **and a false relay opened** (2 of 3 contexts): the meta request was treated as a knowledge question. After: "Short version: I'm an AI assistant…", no relay. |
| Talk to someone | 3 of 3 | 3 of 3 | Holding reply, handoff queued, nothing else asked. **Gap, not fixed:** it does not ask how to reach them (Q-P2b is still open). |
| No email | 3 of 3 | 3 of 3 | "No problem, we can skip that"; contact status `declined`; never asked again. |

Total: **11 of 18 before, 18 of 18 after** (*reading, my criteria; the fixes were made after seeing the failures, so the after number is not independent evidence*).

## What I changed because of it
- `src/customer_layer/repair.py`: "that's not what I asked" and "straight answer" are repairs of the conversation, not questions for the knowledge base. Copy and patterns are ported from the scripted widget's repair table (draft, owner to approve in the backend); tiers escalate on repeats. They never open a relay or ask a discovery question.
- "I don't know" is acknowledged kindly even with nothing pending.
- Router gap (from the qualitative assessment): a question about a known unknown (pricing, security, setup, contracts) now gets the honest "no verified answer" line and the relay in every state, including objection and hesitation; before, the objection template answered it. Held-out `heldout_objection_questions.json`: **2 of 10 before (4 of 10 after I corrected my own mislabel of the contract case, which is an intervention by design) to 10 of 10 after**. Also fixed on the way: "where is our data stored, can we choose the region" is a security question, not regional availability.

## Limits
- Three contexts and one phrasing each. Real visitors vary: "no that's wrong" or "you're not listening" are not in the repair pattern.
- The after number rests on my own criteria. A visitor who says "I don't know" about an earlier question, not the pending one, is not handled.
- The repair copy is ported from the widget; the owner has not approved it for the backend.
