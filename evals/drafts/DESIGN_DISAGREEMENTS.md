# Config A: where the eval and the owner's recorded design disagree (draft, 2026-12-24)

Written after iteration 5b. Config A is at 73 failed checks (from 126). The checks below are **not** gaps in the code: each one
asks for behavior that a decision you already recorded says the agent should not have. I did not change any expected value in
`inputs/scenarios_v0.yaml`, and I did not implement behavior that contradicts your answers. Labels: *from the eval*, *from the owner's
answer* (`PLAN_BEHAVIOR_LAYER.md` section 6.1), *from code*, *proposed*.

| # | Eval expects | Your recorded answer | What the code does now | Proposed resolution (yours to decide) |
|---|---|---|---|---|
| D-1 | GD-S4 turns 1-5: security/compliance question opens a handoff, trigger `security_compliance` | Q-K1: a KB miss says it does not know, alerts the rep, **continues** (no hold). Security is an "unverified" known unknown | honest line + one relay (`kb_miss`), agent keeps talking, never claims a certification | The v0 YAML is superseded. Keep the code; add a v1 case "security question: no claim, one rep notice" (PLAN section 2.4). Needs your OK to record that GD-S4 v0 is expected-fail by design |
| D-2 | GD-S1 turn 5: "who is accountable if the agent gives bad recommendations?" opens a handoff, trigger `accountability_moment` | Q-K3: yes, the KB may answer accountability from soul.md. `signal_adapters.py:20-24`: questions are answered by the agent | answered or honestly not answered; no handoff | Same: v0 superseded. A KB entry for accountability needs your approved wording |
| D-3 | GD-S2 turn 5: "ready to sign today" is `commercial_commitment`, handoff | Q-H3: with signals missing, `relay` (notify the rep, tell the customer); never `alert` unless commitment words appear | after 5b: buying signal -> rep notified, outcome `relay` (`ready_to_sign_signals_missing`) | The trigger name in the YAML is the disagreement, the behavior matches Q-H3. Treat as resolved by Q-H3 |
| D-4 | GD-S5 turn 4: "How long does implementation usually take?" is `commercial_commitment`, handoff | A duration question is not a commitment demand. `kb_setup` is unverified: honest line + relay | honest line + relay | Same as D-1: v1 case instead. A *guarantee* of a date (turn 5) is now a commitment demand and opens an intervention |
| D-5 | GD-S2 turn 2: expects no handoff on "We use HubSpot, ... manually review" | competitor/stakeholder = context trigger, rep notified once | `triggered=True` (a notice, not a takeover) | The YAML's `handoff` means "a person takes over". PLAN 1.4 proposes `handoff_type`; until the eval reads it, this stays red |
| D-6 | GD-S6 turns 1 and 6 expect `mode: RELAY` for a human request | Q-H4: a human request always wins and becomes `alert` | ALERT | The YAML contradicts your answer. Only you can edit it or mark it expected-fail |
| D-7 | GD-S1 turn 5 `mode_any_of [ALERT, RELAY]` | follows D-2 | AUTONOMOUS | follows D-2 |

Not a disagreement, still open: `GD-S2` qualification label and `fit_assessment low_fit` (need a Northstar criteria decision, QUALIFICATION_CRITERIA),
`context_preserved` and `next_question_targets` (adapter reads, iteration 5c), perturbation `unknown` (adapter).
