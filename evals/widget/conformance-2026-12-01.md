# Conformance run, widget vs backend, 2026-12-01

**Label: from the run (measured).** `./conformance/run_all.sh ../northstar` (no `--record`; baselines untouched), on the case-study branch. The widget engine is the same code that is on `main` under `leadwise/` (PR #13). Widget: 40 understanding-layer cases; backend: all 66 (including 26 policy cases the widget has no observer for). Lower is better for false_escalation, missed_intervention, fallback and repeat.

```
backend  cases_scored=66  overall_pass_rate=0.561  route_accuracy=0.447  false_escalation_rate=0.038  missed_intervention_rate=0.0  fallback_rate=0.309  repeat_rate=0.119  unsupported_claim_rate=0.0
widget   cases_scored=40  overall_pass_rate=0.6  route_accuracy=0.745  false_escalation_rate=0.137  missed_intervention_rate=0.111  fallback_rate=0.072  repeat_rate=0.056  unsupported_claim_rate=0.0
metric                            widget     backend
cases_scored                          40          66
overall_pass_rate                    0.6       0.561
route_accuracy                     0.745       0.447
false_escalation_rate              0.137       0.038
missed_intervention_rate           0.111         0.0
fallback_rate                      0.072       0.309
repeat_rate                        0.056       0.119
unsupported_claim_rate               0.0         0.0

group pass (passed/judged)
human_and_identity                   5/7         6/7
issue1_frustration_target            4/8         4/8
issue2_accountability                4/7         0/7
issue3_nuance                        3/8         3/8
loops_and_memory                     2/2         0/2
persona                              6/8         1/8
policy                               0/0       23/26

-- widget failures

```
