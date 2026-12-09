# Trust signals: a separate record of what visitors actually do (DRAFT spec)

**Status: draft v0.1, 2026-12-09. Spec only: no agent source was changed and nothing was run.** Decision (owner, 2026-12-09): keep the trust state machine as the posture selector and add a **separate record of trust signals**. Building it changes agent source, so it needs your go-ahead as its own iteration and a row in `evals/ITERATIONS.md`.

Labels: **[code]**, **[docs]**, **[proposed]**, **[inferred]**.

## 1. Why a separate record
The trust state machine tracks the visitor's *mindset stage* and picks the agent's posture **[code: `trust_state_machine.py`]**. Its `trust_score` is sentiment mapped to three values **[code: `signal_adapters.py:72-81`]**, which cannot say whether the agent earned trust. A separate record observes *what the visitor does after the agent acts*, so reviewers can ask "did that behavior help?" with evidence.

## 2. Rules for the record (design constraints) **[proposed, from `soul.md`]**
1. **Observation only.** It never feeds a decision, a reply, a trigger or a score that picks what the agent does next. (Same rule as the decision trace, INV-25 **[docs: `INVARIANTS.md`]**.) Otherwise the agent could learn to chase the signal, which is the manipulation `soul.md` forbids.
2. **No single "trust score".** Events are recorded individually with their evidence. Combining them waits until real data shows what they mean.
3. **Never shown to the visitor.** And not used as leverage ("data is context, not ammunition", `soul.md` value 7).
4. **Rep-facing use only if honest.** If it appears in a rep brief, it states events as events, not as an inflated read of the lead (`soul.md` value 5).
5. **No metric rewards a higher count of any event.** Same stance as for trust state **[docs: `SUCCESS_METRICS.md` M0]**.
6. **Ambiguous events stay ambiguous.** Declining to share something is a boundary the agent must respect, not distrust. Asking for a person can be a preference, not a verdict on the agent.

## 3. Candidate events
"Today" means observable from fields the pipeline already extracts: intent, urgency, sentiment, objection type, human request, buying signal, sentiment target (who the frustration is aimed at), identity question, turn count **[code: `evals/adapter.py`, `signal_adapters.py`]**.

| ID | Event | What it may suggest (not a conclusion) | Observable today? | Needs |
|---|---|---|---|---|
| E1 | `continued_after_reply`: the visitor sent another message after an agent reply | Engagement; weak | Yes (turn count) | nothing |
| E2 | `repeated_own_question`: the visitor's message nearly duplicates their previous one | The agent may have missed or misread it | Not yet | A small text-similarity check |
| E3 | `repair_phrase`: "that's not what I asked", "no, I meant" | A direct signal the agent missed | Not yet in the backend (the widget has repair intents) | A rule, or the LLM interpreter later |
| E4 | `frustration_at_agent`: negative sentiment aimed at the agent | Trust broke on this turn | Yes (`sentiment_target` not a non-agent target) | nothing |
| E5 | `human_request`: asks for a person | Ambiguous: preference or distrust | Yes | nothing |
| E6 | `identity_question`: asks whether it is an AI | Neutral: checking honesty; the answer matters, not the event | Yes | nothing |
| E7 | `answered_agent_question`: replied to what the agent asked | Cooperation | No | Memory of questions asked (M3) |
| E8 | `shared_contact`: gave a work email | Strong willingness | No | Contact capture (M8) |
| E9 | `declined_to_share`: refused a request for information | A boundary to respect, **not** distrust | No | Contact capture (M8) |
| E10 | `accepted_handoff`: accepted the offered person | Willingness to continue with the company | Widget only | Handoff acceptance in the backend |
| E11 | `abandoned`: session ended after an agent reply | Unknown cause | No | Session lifecycle |
| E12 | `returned`: came back later | Interest, possible trust | No | Visitor identity |

**v0 proposal:** record E1, E2, E4, E5, E6 (E3 once a rule exists). The rest wait for the features they need.

## 4. Record shape **[proposed]**
One entry per turn, kept apart from `decision_trace` so it cannot leak into decisions:
```
trust_signals: [
  { "event": "repeated_own_question",
    "evidence": "<quoted visitor text, max 200 chars>",
    "after_agent_action": { "response_source": "...", "reply_id": "...", "trigger": "..." },
    "turn": 4 }
]
```
Rep-only access, same as the decision trace. The `after_agent_action` link is what lets a reviewer connect an event to the behavior that preceded it.

## 5. What it can and cannot support
- **Can:** show reviewers which behavior preceded a visitor's frustration or repeat; give a pattern across role-played conversations ("security questions answered with the fallback are followed by E2 or E4 in 4 of 5 sessions").
- **Cannot, on today's data:** show that visitors trust the agent. The scenarios are author-written scripts, so events in them are authored, not observed.
- **First valid use:** the role-play study with 3 to 5 participants who did not write the scenarios (`TASKS.md`, "Someday"). Until then, build the record, run it, and report **nothing** from scripted runs as a trust result.

## 6. How to check the record itself
Detection rules are deterministic, so they can be unit tested like the extractor. Test each rule against hand-labelled turns, including near-misses (a visitor who repeats a number for emphasis is not repeating a missed question). Report precision on a held-out set written first, as in iteration 1.

## 7. Open questions
- **T1.** Is E5 (asking for a person) recorded as an event at all, given it is ambiguous? Proposed: record it, never interpret it.
- **T2.** Should events appear in the rep brief? Proposed: not in v0.
- **T3.** Retention: how long are events kept per visitor, and are they deleted with the conversation? **[owner decision; links to the privacy gap in `ARD.md` §6]**
- **T4.** Go-ahead to implement v0 as its own iteration, and in which position relative to grey-area recognition (the trust map puts grey-area recognition first).
