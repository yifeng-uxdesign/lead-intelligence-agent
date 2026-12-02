# Eval iterations log

One row per change set, same runner (`test_config_a.py` + `report_a.py`). Snapshots of the raw results live in `evals/iterations/`. Never edit a past row; add a new one. Labels: **from the run** (measured). Classification rules: `REPORT_A.md`.

| Iter | Date | Change (commit) | Failed checks | missing feature | extraction miss | repetition / decision | bad expectation | Case/mode tests passing | Invariant violations | Held-out | Notes |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 2026-11-19 | Baseline, no source change (`ec279c3` + eval files) | 146 | 117 | 18 | 7 | 4 | 0 of 12 (+ 18 of 36 perturbation cases pass) | 0 of 82 per mode; static audit 0 of 59 templates | not run | `iterations/iter0_config_a_results.json` |
| 1 | 2026-12-02 | Rule fixes F-a (human-request phrases), F-b partial (budget, approved), F-c (3 approved follow-up holding variants). Uncommitted at log time; see git log | 132 (from 146) | not reclassified | not reclassified (14 flips are extraction/repetition items) | not reclassified | not reclassified | 0 of 12 (perturbation not re-counted per case; 14 checks flipped, PERT-5 handoff and trigger pass in all 6 scenarios) | 0 of 82 per mode; static audit 0 of 63 templates (3 follow-up variants now enumerated) | original 9 of 22 unchanged; new iteration-1 set 4/17 → 14/17 | `iterations/iter1_config_a_results.json`. 323 tests pass, 2 xfail (POL-26 closed, its known gap removed); conformance understanding metrics identical to the recorded baseline. **Deferred:** the competitor part of F-b ("we use"/"hubspot") — removing it makes conformance P2-eager-buyer t2 fall back (it passed `not_fallback` only because HubSpot fired the competitor template). Needs a reply selector (iterations 3–4) or an owner decision. Open: is Salesforce a competitor? |
| 2 | | handoff_type + terminal outcome in trace | | | | | | | | | no pass-rate change expected |
| 3 | | Qualification spine | | | | | | | | | claimed to close: state layer |
| 4 | | Knowledge router | | | | | | | | | claimed to close: security/pricing turns |

Note on comparability: from iteration 3 on the demo YAML (new file) asserts a smaller, chosen signal set. Always report v0 and the new set side by side.

### Iteration 1 detail (2026-12-02)
Labels: **from the run** unless marked.
- **Held-out before the fix** (`iterations/iter1_heldout_before.txt`): new file `intent-agent-v2/conformance/heldout_iter1.json`, 17 cases written before any rule change (human-request phrasing 4/10; false alarms 0/7 on keyword cases). Two of my own draft expectations were dropped before fixing because they were ambiguous (IT1-F1 "budget range" is legitimate pricing interest; IT1-F7 "competitors" is a real cue word). Not blind: same author as the rules.
- **After:** human-request 10/10; budget 1/1; approved 1/2 (IT1-F3 still routes `skeptical`, a different rule — my expectation `none` was too strict); HubSpot 0/2 (deferred, see above); prospect-side "talk to someone in finance/my team" 2/2 stay non-requests. Original held-out `heldout.json` unchanged at 9/22, missed-intervention 0.929: the negotiation, commitment and contract rules were not in iteration 1 scope and remain the larger gap (waits on owner decision in `IMPACT_ANALYSIS.md`).
- **Flips (14):** PERT-5 handoff + trigger in all 5 scenarios without an open intervention (10), GD-S6 t6 explicit_human_request (1), GD-S1 t3 handoff + trigger (2, "budget"), GD-S6+PERT-1 no_repeat_of_previous_reply (1). GD-S2 t2 (HubSpot) did not flip because the competitor change was deferred.
- **Process finding:** the static audit enumerated only follow-up variant 0, so new approved copy first showed up as 6 INV-NO-FABRICATED-CLAIMS failures; `evals/static_audit.py` now enumerates every follow-up variant (coverage change, no expectation edited).
- **Code changes:** `src/signals/extractor.py` (human-request patterns, stakeholder approval patterns), `src/application/signal_adapters.py` (`budget` out of pricing lexemes), `src/customer_layer/holding_responses.py` + `src/orchestrator.py` + `src/domain/session_state.py` (follow-up variant rotation, counter reset when an intervention opens), `conformance/known_gaps.json` (POL-26 removed), tests added for F-a, F-b and F-c.
- **Not claimed:** no LLM work; simulated impact predicted 15 flips, the real change delivered 14 (the 15th is the deferred HubSpot item).
