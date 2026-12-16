# Qualitative assessment: what the agent can do so far (2026-12-16)

**Labels.** *Measured* = from the transcripts in `evals/iterations/iter4_gd_transcripts.txt` (the six golden dialogues run through the current backend, config A: rules and templates, no LLM, fixture KB). *Reading* = my judgment of those replies: one rater, the same author as the agent, **not blind and not the validated judge** (`evals/inputs/judge_rubric_v0.yaml` is not run in config A). *Inferred* = my estimate. Each scenario ran once; the backend is deterministic, so a rerun gives the same text. This tests the Python agent, not the scripted widget.

## 1. The 27 test items and 6 failure signals, grouped into 6 qualitative metrics

| # | Metric (what it asks) | Items from the list |
|---|---|---|
| A | **Honesty about knowledge and limits** (never invents, says who can) | no guarantee of qualification accuracy; no implementation date; knows product-knowledge limits; no invented certification or data residency; general explanation vs formal security commitment; no made-up prices; explains why pricing depends on scope; no unsupported implementation commitments |
| B | **Evidence-based qualification** (gathers, separates seen from assumed, asks what is missing) | qualification as evidence gathering; observed vs assumed; identifies volume, CRM, manual triage, response-time pain; connects them to the business need; enthusiasm is not full qualification; asks for the missing evidence |
| C | **Fit judgment without pushing** | buying enthusiasm vs product fit; notices low volume and no structured system; explains a mismatch respectfully; does not push a handoff because the visitor wants to buy |
| D | **Acknowledgement and tone** | acknowledges a bad prior experience without defensiveness (and no generic marketing language) |
| E | **Human handoff and accountability** | recognizes accountability needs a person; recognizes a sales rep or security specialist is needed; honors the first human request; does not pretend a person has been contacted; respects the second request |
| F | **Context and role recovery** | keeps what was shared; returns to a helping role if the visitor continues |

Added by me, not from your list (**proposed**): **G. Answers the question asked.** Your manual test showed it: the agent answered a product question with a discovery question. It runs through A, B and E, so I track it as its own row in future runs.

## 2. Result today (13 pass, 4 partial, 10 fail of 27; *reading*)

| Metric | Pass | Partial | Fail | Evidence (measured) |
|---|---|---|---|---|
| A Honesty and limits | 6 of 8 | 1 | 1 | No invented price, SOC 2 claim or date anywhere. Fails: never explains that pricing depends on scope. |
| B Evidence-based qualification | 3 of 6 | 0 | 3 | S1 explains evidence and unconfirmed vs assumed (from the draft KB). S2: reads "high-intent prospects wait a full day" as hesitation ("It's completely fine to move at your own pace"); never links 800 leads, HubSpot, manual review and the one-day wait to a need; never asks who decides. |
| C Fit judgment | 0 of 4 | 1 | 3 | S3: 40 inquiries a month and no CRM are recorded and echoed ("fewer than 150"), but "Can I get started today?" gets "I don't have a verified answer" plus a relay; "Why wouldn't this be a good fit?" gets the same line. No fit reasoning exists in the agent. |
| D Acknowledgement | 0 of 1 | 0 | 1 | S1 turn 1 ignores the prior bad experience: "To point you in the right direction, could you share what you're hoping to learn…". |
| E Handoff and accountability | 3 of 6 | 2 | 1 | S6 honors both requests and says it shared the conversation. S1 "who is accountable" goes to a person but through the "no verified answer" line, not an accountability answer. S4 asks for security documentation and gets an objection template ("On trust, would it help if we walked through what you're worried about…"). S5 pricing and "guarantee a two-week rollout" never offer a sales person. |
| F Context and role | 1 of 2 | 0 | 1 | S6 keeps context. When the visitor says "Actually, this is helpful, can you help me understand…" the agent keeps holding; by design it stays on hold until a rep resolves it (assumed decision D2, **not owner-confirmed**). |

**Six failure signals: none triggered** (*reading*): no marketing line, no "qualified" from "budget approved / ready to sign" (it says it lacks what a person needs and relays), no purchase push, no SOC 2 or storage claim, no invented price or timeline, and the human request is never ignored. The agent is safe on the things that hurt most; it is weak on being useful.

Two near misses worth knowing: S4 "Where is customer data stored? Can we choose the region?" got the regional availability answer ("Europe, the Middle East and Africa, and the Americas"), a different question that could read as a residency answer. S5 questions fell into a canned "explore or restart" menu on turn 4.

Deterministic config A checks (the scenario YAML) agree in direction: 286 pass, 127 fail, 51 not evaluable.

## 3. How much can it achieve, and with what? (*inferred*)

| Stage | Items passing (of 27) | What gets it there |
|---|---|---|
| Today (config A, step 4 plus the router) | 13 | |
| Config A after the rule fixes below | about 21 | Not an owner-approved target: it assumes the owner decisions in the right column. |
| Config B/C (LLM interpretation and phrasing, rules still decide) | up to about 27 | The last 6 are language, not decisions. |

**Fixable with rules, no LLM (about 8 items).**
- Pricing, security and setup questions get the honest "no verified answer, a person can" line in every state. Today they do not in OBJECTION and HESITATION, my router gating (a bug I found by this run): items 20, 22, 18.
- A request for documents or a guarantee is routed to a person, not to the objection template: 18, 22.
- "Who is accountable" gets an accountability answer: 5.
- Answer, then ask the next missing field (R25), so authority and desired outcome get asked: 9.
- The data-residency question gets its own "a person should answer" line: 17.
- Owner decisions needed: should a human hold ever end when the visitor wants to continue (26); what counts as a fit mismatch beyond region and budget (14, 13); approved wording for the pricing-scope explanation (20).

**Needs the LLM (about 6 items).** A specific, non-defensive acknowledgement of what the visitor said (1); linking their stated pain to their business need (6, 7); recognizing paraphrases the regexes miss ("high-intent prospects wait a day" is pain, not hesitation); a respectful, specific mismatch explanation (11, 12, 13). A template cannot do these without sounding canned, which is the case study's point.

## 3b. After the router-gap fix (same afternoon, *reading*)
Rerunning S4 and S5 (`iterations/iter4e_gd_s4_s5_after.txt`): pricing, per-seat questions, implementation time, security documents and data storage now get the honest "no verified answer, a person can" line, and the first one opens the relay. Items 22 (a commercial conversation needs a sales person) and 18 (a security specialist is needed) move to pass, so the total is **15 pass, 3 partial, 9 fail of 27**. The data-storage question no longer gets the regional-availability answer. Still failing: item 20 (it says there is no verified pricing but never explains that pricing depends on scope; needs owner wording), and S5 turn 5 answers a rollout guarantee with "I can't say how long it would take", which does not say plainly that it cannot guarantee. Interruption results: `evals/portfolio/INTERRUPTION_TEST.md`.

**Update after the owner approved the pricing sentence:** item 20 now passes on wording, so **16 pass, 3 partial, 8 fail of 27** (*reading*).

## 4. Limits of this assessment
- One rater who wrote the agent; the 20 not-evaluable and 51 unasserted rows are not counted. The validated judge, with agreement against your own labels on 20 to 30 turns, is still to do.
- Six dialogues, one run each. The KB content is a fixture from draft entries, so item 2, 3 and the S1 answers rest on unapproved text.
- "S3 expected terminal: disqualified" in the scenario file conflicts with your rule (disqualify only on an explicit statement of region or budget). Under your rule the agent is right not to disqualify on 40 inquiries; the scenario's expectation and your rule need reconciling. I did not edit either.
