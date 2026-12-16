# Category map: signals, state, triggers, handoffs, replies, content (v0.1 draft)

Status: **draft for the owner to correct**. Written 2026-12-09 from `evals/MAPPING.md`, `intent-agent-v2` code and `northstar/KNOWLEDGE_BASE.md`. Nothing here changes code or eval expectations.

Labels: **code** (file cited), **owner** (the owner's own docs or message), **proposed** (made up here, to be accepted or rejected), **inferred**.

## 1. The one idea that ties the categories together

Each turn is one pass through the same chain (code: `src/orchestrator.py` `run_turn`):

**message → signals (what was said) → state (where the visitor and the lead are) → triggers (does this need a person's attention) → decisions (handoff type, collaboration mode, delivery) → reply (what the visitor sees, built from content)**

The owner's list mixed two things: *what the agent does* (backend) and *what kinds of thing flow through it* (signals, triggers, content). The map separates them: the six columns are the chain; the categories you listed sit in columns.

## 2. The six columns

### A. Signals: what the agent reads from a message
| Group | Members | Status |
|---|---|---|
| Message signals | `intent`, `urgency`, `sentiment`, `objection_type`, `human_request`, `competitor_mention`, `buying_signal`, `stakeholder_signal`, `sentiment_target`, `identity_question` (10 fields) | code: `signals/extractor.py:419-449` |
| Wording signals (raw text) | pricing words, negotiation, commitment ("in writing", "refund"), contract/legal ("dpa", "msa") | code: `application/signal_adapters.py:15,25-51,90-130` |
| Topic signals (**proposed group**) | the kind of question: accountability, security, certification, data residency, third-party LLM, documentation, implementation timeline, pricing model | proposed. Code: none of these exist (`MAPPING.md` §2). They are what the owner calls accountability/security "triggers", see §3 |
| Business-fact signals (qualification inputs) | inbound volume, CRM present, company size, response-time pain, channels, rep adoption, etc. | owner YAML; code: none exist |
| Trust-observation signals | E1–E12 events after the agent acts (continued, repeated question, repair phrase, asked for a person…) | proposed, spec only: `evals/drafts/TRUST_SIGNALS.md`; observation only, never a decision input |

Answer to "what else besides extraction and trust?": **topic signals** and **business-fact signals** are the two missing groups. Both are made up here and not in code.

### B. State: what the agent estimates and remembers
| State | What it holds | Status |
|---|---|---|
| Mindset state (called "trust state" in code) | AWARENESS, CURIOSITY, EVALUATION, HESITATION, OBJECTION, TRUST_BUILDING, DECISION_READY, COMMITMENT; selects reply posture | code: `customer_layer/trust_state_machine.py:14-24`. Inferred: it is a stage, not earned trust (see `TRUST_MAP.md`) |
| Lead-capture / qualification state | what is known about the business, whether it fits, qualified / uncertain / disqualified | not built (`MAPPING.md` open question 4); owner design M2 in `PLAN_BEHAVIOR_LAYER.md` |
| Session state | mode, turn count, last trigger, open interventions, rep notices, repeat streak | code: `domain/session_state.py:15-35` |
| Memory of what was said | signals kept per turn so the agent does not re-ask | not built (`context_preserved`) |

### C. Triggers: when something needs a person's attention
Existing 9 (code: `domain/trigger_catalog.py`, precedence at `:60-70`):
- **Intervention** (agent holds, holding copy): human_request, frustration, commitment_demand, pricing_negotiation, contract_legal_ask.
- **Attention** (rep notified as hot, agent continues): strong_buying_signal, pricing_discussion.
- **Context** (rep told once, agent answers): competitor_mention, stakeholder_approval_needed.

Relation to the owner's names:
- **Decision trigger** ≈ `strong_buying_signal` (attention). Code. No separate decision trigger exists. Inferred.
- **Accountability trigger** (`accountability_moment`): does not exist. Code says accountability *questions* are answered by the agent (`signal_adapters.py:20-24`); only *demands for a commitment* hold, and those are `commitment_demand`. **Proposed split:** accountability question = topic signal + approved answer; accountability demand = existing `commitment_demand`. So it is probably not a new trigger.
- **Security / compliance trigger**: does not exist. **Proposed:** a *context* or *attention* trigger that tells the rep and routes the answer to "a person can tell you" until approved entries exist, because the knowledge base lists security as a known unknown.
- Other candidates (**proposed**): `poor_fit` (qualification outcome, not a trigger), `relay_uncertain_fit` (owner design M6), `visitor_withdrew_request`.

### D. Decisions: what the agent decides each turn
| Decision | Values | Status |
|---|---|---|
| Handoff type | alert (built); relay, qualified (planned); disqualified and informational_only are outcomes, not handoffs | owner design `PLAN_BEHAVIOR_LAYER.md`; only alert exists in code |
| Collaboration mode | AUTONOMOUS, ALERT, SHADOW, RELAY | code: `mode_state_machine.py:12-18` |
| Delivery authorization | what may reach the visitor, fails closed | code: `delivery_policy.py` |
| Qualified lead or not | needs qualification state | not built |

Note: "who to collaborate with" in the owner's message is the collaboration mode. Handoff type says *what is passed on*; mode says *who speaks next*.

### E. Reply types (the frontend response behavior)
| Type | When | Status |
|---|---|---|
| Posture reply | normal turn, chosen by mindset state | code: `behavior_engine.py:34-46,117-234` |
| Holding copy | intervention trigger; static, approved, with AI-disclosure prefix | code: `holding_responses.py:27-96` |
| Notice phrase | a context or attention trigger acknowledged inside a reply | code: `orchestrator.py:239-244` |
| Loop breaker | same reply would repeat | code: `fallback_variants.py:21-32` |
| Identity disclosure | visitor asks if it is an AI | code: `behavior_engine.py` |
| Knowledge answer | answer from an approved entry | not built (K01–K12 are all `draft`) |
| Clarifying question | ask for a missing business fact | not built (needs question policy, M9) |
| Rep-side drafts | draft_for_rep (RELAY), rep_suggestion (SHADOW) | target only in `taxonomy.json` |

"Explain information" in the owner's list is the **knowledge answer**, which does not exist yet.

### F. Content types (what a knowledge answer is about)
From the knowledge base (owner: `northstar/KNOWLEDGE_BASE.md`; all 12 entries `draft`, none approved) grouped (**grouping proposed**):
| Content type | Entries or items | Who answers today |
|---|---|---|
| Product and how it works | K01 what the product is, K02 how a conversation works, K07 working alongside teams | draft only |
| Honesty about itself | K03 it is an AI, K04 what it will not do | draft only; identity disclosure exists in code |
| People and handoff | K05 when a person joins, K06 what the team sees | draft only |
| Visitor's choices and data | K08 pace and choices, K09 what it does with what you share, K10 what it asks about | draft only |
| Partners and availability | K11, K12 | draft only |
| **Pricing** | listed as a known unknown | a person; code gives pricing_discussion (attention) |
| **Deployment and technical** (integrations, setup effort) | known unknowns | a person |
| **Security and compliance** (certifications, data residency, third-party LLM) | known unknown | a person |
| **Results and comparisons** | known unknowns | a person |
| **Commercial terms** (contracts, SLAs, minimum volume) | known unknowns | a person; contract_legal_ask holds |
| **Languages** | known unknown | a person |

Answer to "what else besides product, pricing, deployment?": **security and compliance**, **results and comparisons**, **commercial terms**, **honesty about itself**, **people and handoff**, **visitor's choices and data**. The first four are the ones where a wrong answer costs trust, so they route to a person until approved.

## 3. Relationships (the part that changes how to build)

1. A **topic signal** plus a **content type** decide whether the agent answers or hands over. That is the router (M4 in the owner's plan). Today there is no router, so every topic gets a posture template.
2. **Triggers** come from signals, not from content: a pricing *question* is content; a pricing *negotiation* is a trigger.
3. **Handoff type** follows **qualification state** plus trigger class, not the mindset state. Mindset state only chooses tone.
4. **Trust-observation signals** feed review and the eval only. They never feed the chain above.

## 4. Questions for the owner (decisions are yours; nothing assumed)
- C1. Is "accountability" a question the agent may answer (code today), a demand it must hold on (`commitment_demand`), or both with a split as proposed?
- C2. Should security/compliance questions be a trigger (rep is told) or only a content type routed to "a person can tell you"?
- C3. Is "decision trigger" meant to be `strong_buying_signal`, or a new moment such as asking for a quote or start date?
- C4. Keep the names "trust state" and "lead capture state", or rename to mindset state and qualification state (proposed) to avoid promising earned trust?
- C5. Accept the content-type grouping above for the knowledge router?

## Owner answers (2026-12-16; recorded, see `evals/PLAN_BEHAVIOR_LAYER.md` 6.1)
- **C1:** treated as answered by Q-K3 (yes) and F3 (yes): an accountability *question* is answered from approved text; an accountability *demand* is `commitment_demand`. Unless the owner objects.
- **C2:** yes, security and compliance questions are a trigger (rep is told).
- **C3:** a decision moment may be a strong buying signal, a quote request, or reporting research results (the last needs a definition).
- **C4:** lead capture state is renamed **qualification state**. "Trust state" stays until the owner says otherwise.
- **C5:** yes.

