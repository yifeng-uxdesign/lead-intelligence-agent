## 0. Answer in short

**Rule fixes reach about 10% of the failed checks; missing features and open decisions account for about 87%.** Simulating the three planned iteration-1 fixes (runtime patches, no source change) flips **15 of 146** failed checks to pass. The rest need a feature (103 checks, 71%: knowledge router 38, qualification and signal fields 33, memory and question policy 15, poor-fit 7, unknown-signal state 6, reply content selection 4), or your decision on what the expectation should be (24 checks, 16%), or more extraction rules that are not part of F-a/F-b/F-c (4 checks, 3%). Counts are per check, an upper bound for what a feature could unlock, and one cause often produces several checks (free-text, structured, perturbation).

So iteration 1 is worth doing for **safety and honest measurement, not for the pass rate**. The pass rate moves mainly with the knowledge router and the qualification spine.

## How the missing features cause the failures (mechanisms)

1. **No knowledge router (M4) → 38 checks.** A security, accountability or pricing-structure question has no topic to match, so the agent answers with the generic trust-state template ("what matters most to you about trust?") or a canned loop-breaker. The expected alert or notice never fires, and the signal checks for each topic fail. Heaviest in GD-S4 (14), then GD-S1 (7: explainability, false positives, evidence, accountability) and GD-S5 (4). No rule fix reaches these: the topic does not exist in code.
2. **No signal fields, memory or qualification (M2, M3, M8) → 54 checks together.** Volume, CRM, authority, timeline and channels are not extracted (34 of 44 signal placeholders have no field), nothing is remembered between turns (`context_preserved`), and no qualified/uncertain/disqualified result exists. These checks sit in GD-S2, GD-S3 and GD-S6.
3. **The repetition cascade (reply content selection) is a consequence, not a separate bug.** The reply is chosen only by trust state and one topic word. When the state stays CURIOSITY and the topic is empty, the same template comes back, `guard_against_repetition` sees the repeat and substitutes a canned loop-breaker (section 5: GD-S3 turns 2 to 5, GD-S1 and GD-S4 twice each, GD-S5 twice). The simulated F-c did not touch any of these checks. What removes them is something that chooses a different reply: a router (M4), memory (M3) and a question policy (M9). Polishing the loop-breaker text would hide the symptom.
4. **Your open decisions (24 checks)** are the pricing-as-handoff expectations (GD-S5), the `commercial_commitment` expectation, and RELAY for a human request (GD-S6). Until they are decided the checks cannot be sorted into "fix", "feature" or "drop the case". They cost nothing to resolve and unlock the sort.

## What the simulated rule fixes did, check by check

- **F-a (human-request phrases): 11 checks flip.** "Let me talk to someone" becomes a human request in all five scenarios without an open intervention (10 checks, PERT-5) and "I still want to talk to someone" in GD-S6 turn 6. This is the highest value fix and the one that addresses a safety failure (a missed human request).
- **F-b (keyword false alarms): 3 checks flip, 1 regresses.** "budget" no longer fires a pricing alert in a hypothetical question (GD-S1 turn 3, two checks), and "We use HubSpot" no longer counts as a competitor mention (GD-S2 turn 2). **One check goes from pass to fail:** GD-S5 turn 1 `competitive_evaluation` was passing only because the word "HubSpot" tripped `competitor_mention`; the sentence ("looking at a few vendors") has no real cue. The fix removes a coincidence and reveals a genuine miss. Rule fixes can lower a pass count while making the measurement honest.
- **F-c (follow-up holding variants): 1 real flip** (GD-S6 `no_repeat_of_previous_reply`). Six other checks "regressed" only because my simulated variant sentences are not in the approved template bank, so the provenance invariant flagged them. This is the invariant working as intended: any new copy must be added to the approved bank (and to `APPROVED_HOLDING_RESPONSES`) in the same change.
- **Combined:** 146 → 138 failed checks in the simulation; 15 flips to pass, 1 coincidence exposed, 6 artifacts of unapproved simulated copy (resolved by approving the copy).

## Two findings that change how iteration 1 should be scoped

1. **The held-out guard is blind to F-a and F-b.** The held-out set scored 9 of 22 before and after every patch, because it tests negotiation, commitment and contract phrasing, not human-request phrasing or the keyword false alarms. Its missed-intervention rate is **0.929** (13 of 14 interventions missed, consistent with `intent-agent-v2/CLAUDE.md`). Two consequences: (a) iteration 1 needs **new held-out items** for human-request phrasing and false-alarm phrasing, kept in a new file so I cannot tune to them; (b) the larger rule-quality gap is the narrow lexical rules for negotiation, commitment and contract asks. GD-S5 (guarantee a rollout in two weeks) and GD-S2 (ready to sign) depend on them. Decide whether iteration 1 covers them or whether they wait for the LLM extraction prototype (config C), where a paraphrase-tolerant interpreter is the natural fix.
2. **Rule fixes cannot reach the biggest blocks**, so if the demo needs persona scenarios A, B and C to work, the order of value is: decisions (free) → knowledge router (26%) → qualification and memory (33%) → rule fixes (10%, mostly safety). Iteration 1 stays first because it is small, safe and fixes the safety item, not because it moves the number most.

## Caveats
- The patches approximate the fixes; the real implementation will differ.
- Attribution gives each failed check one primary blocker; some need two or more features.
- Check counts overcount root causes (the same missing placeholder fails in several runs).
- This analysis is scenario-based and author-written; no real-user data.
