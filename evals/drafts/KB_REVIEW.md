# KB review sheet (generated 2026-12-16, for the owner)

Every answer the knowledge router can give, in the order it is matched (first match wins). **Status: draft, nothing here is approved.** Edit the `Answer` text or mark `Decision`. The source of each answer is the owner's draft `northstar/KNOWLEDGE_BASE.md` (K01-K15) as wired into the scripted widget; entries marked *proposed pattern* use your known-unknowns sentence but a matching pattern I wrote.

`answer` = the agent states it. `unverified` = the agent says there is no verified answer and opens a relay (a person follows up).

## 1. `kb_security` — unverified
- **Matches questions like:** `\b(security|secure|safe|privacy|compliance|complian\w+|gdpr|soc ?2|iso ?27001|data (storage|retention|residency|location)|retention|encrypt\w*|stored|hosted|hosting)\b`
- **Origin:** proposed pattern; sentence from the owner's known-unknowns table
- **Answer:** That's one a person should answer directly, so you get it right.
- **Decision:** [ ] approve  [ ] edit  [ ] remove

## 2. `kb_diff` — answer
- **Matches questions like:** `\b(how|why)\b.{0,25}\b(different|differs?|better|unlike)\b|\bblack.?box\b|\bwhy (should|would) (i|we) (choose|pick|use|trust) (you|northstar|this|it)\b|\bwhat makes (you|northstar|this|it)\b`
- **Origin:** from the owner's draft KB (widget wiring)
- **Answer:** I can only speak to what Northstar is designed to do, not how other products behave. What it’s built around is showing its work, so you’re never asked to trust a bare score. The agent keeps what it was told separate from what it’s guessing, and a person sees both: what was said, what the agent concluded, and what it couldn’t verify. That way your team can check the reasoning.
- **Decision:** [ ] approve  [ ] edit  [ ] remove

## 3. `kb_evidence` — answer
- **Matches questions like:** `\b(see|show|view|know|understand|check)\b.{0,40}\b(evidence|reasoning|basis|why|how (it|the agent) (decides?|concludes?|judges?))\b|\bwhat evidence\b|\bhow (does|do|did) (it|the agent|you) (decide|conclude|judge|know)\b|\bexplain\`
- **Origin:** from the owner's draft KB (widget wiring)
- **Answer:** Yes. For each conversation, a person on your team sees what the visitor actually said, what the agent concluded from it, and anything it couldn’t verify. Nothing is hidden behind a score: each conclusion points back to the words that led to it, so a person can agree with it or correct it.
- **Decision:** [ ] approve  [ ] edit  [ ] remove

## 4. `kb_wrong` — answer
- **Matches questions like:** `\b(what|how)\b.{0,15}\b(if|when)\b.{0,50}\b(wrong|mistake|mistaken|bad (call|lead|recommendation)|no (budget|authority)|turns? out|misjudg\w*|qualif\w+ (someone|the wrong))\b|\bhow (accurate|reliable|trustworthy)\b|\bcan (it|the a`
- **Origin:** from the owner's draft KB (widget wiring)
- **Answer:** The agent doesn’t decide on its own that someone is a buyer. It collects what the person says about budget, timing and who decides, and anything it hasn’t confirmed stays marked as unconfirmed rather than assumed. A person reviews before any commitment is made, so a wrong first impression gets corrected by someone who can stand behind the decision.
- **Decision:** [ ] approve  [ ] edit  [ ] remove

## 5. `kb_person` — answer
- **Matches questions like:** `\bwhen (does|do|would|will) (a|the) (person|human|rep|team)\b|\bwho (steps|takes over|jumps) in\b|\bhow (does|do) (the )?(handoff|hand.?off|escalation)\b`
- **Origin:** from the owner's draft KB (widget wiring)
- **Answer:** A person steps in when you ask for one, when a conversation is getting frustrating, or when a question needs a commitment, like pricing terms, contract or legal questions, or dates. When someone shows strong interest, the team is also told, so they can step in sooner. You can ask for a person at any point.
- **Decision:** [ ] approve  [ ] edit  [ ] remove

## 6. `kb_team_sees` — answer
- **Matches questions like:** `\bwhat (does|do|will) (the|my|our) (team|rep|reps|sales team|person)\b.{0,20}\b(see|get|receive|know)\b|\bhave to repeat (myself|everything)\b`
- **Origin:** from the owner's draft KB (widget wiring)
- **Answer:** When a person joins, they can read the conversation and a short summary, so you shouldn’t have to repeat yourself. The summary is meant to be honest: it doesn’t make things sound better or worse than you said.
- **Decision:** [ ] approve  [ ] edit  [ ] remove

## 7. `kb_collect` — answer
- **Matches questions like:** `\bwhat (information|info|details|questions|data)\b.{0,40}\b(collect|ask(ed)?|need|want|gather|capture)\b|\bwhat (will|would|do) you (normally |usually |typically )?(ask|collect|need|gather)\b`
- **Origin:** from the owner's draft KB (widget wiring)
- **Answer:** Mostly how you handle inquiries today, like roughly how many come in, what tools you use, and what’s been hard. If you’d like someone from the team to follow up, I’d ask for your name and how to reach you. You can skip anything, and I’ll say why I’m asking.
- **Decision:** [ ] approve  [ ] edit  [ ] remove

## 8. `kb_data` — answer
- **Matches questions like:** `\bwhat (happens|do you do|will you do)\b.{0,30}\b(my|our|the)\b.{0,15}\b(info|information|data|details)\b|\b(are|do) you (tracking|recording|storing|saving|keeping)\b`
- **Origin:** from the owner's draft KB (widget wiring)
- **Answer:** What you share is used to help you, for example so you aren’t asked the same thing twice. It isn’t used to pressure you. For specifics about where information is kept and for how long, a person on the team should answer, so you get it right.
- **Decision:** [ ] approve  [ ] edit  [ ] remove

## 9. `kb_pace` — answer
- **Matches questions like:** `\bdo (i|we) have to (share|give|answer|provide)\b|\bcan (i|we) (just )?(look around|browse|skip|stop|pause)\b`
- **Origin:** from the owner's draft KB (widget wiring)
- **Answer:** You’re in control. You can ask questions, skip anything you’d rather not answer, pause, or stop whenever you like.
- **Decision:** [ ] approve  [ ] edit  [ ] remove

## 10. `kb_team` — answer
- **Matches questions like:** `\b(replace|take over|instead of)\b.{0,20}\b(our|the|my)\b.{0,15}\b(reps?|sdrs?|sales team|team)\b|\bdo (i|we) still need (reps?|sdrs?|people)\b`
- **Origin:** from the owner's draft KB (widget wiring)
- **Answer:** It works alongside people on the sales team; it doesn’t replace them. A team can let the assistant reply on its own, have a person approve replies before they’re sent, or have a person lead live while the assistant helps.
- **Decision:** [ ] approve  [ ] edit  [ ] remove

## 11. `kb_partners` — answer
- **Matches questions like:** `\b(partner|partners|agency|agencies|reseller|resell|white.?label|embed(ded)?|consultanc\w+)\b`
- **Origin:** from the owner's draft KB (widget wiring)
- **Answer:** Yes. Northstar works with partners as well as directly with sales teams. A person on the partner team can tell you how it works.
- **Decision:** [ ] approve  [ ] edit  [ ] remove

## 12. `kb_regions` — answer
- **Matches questions like:** `\b(countries|country|region|regions|europe|emea|americas?|apac|asia|available in|supported in|where (are|is) (you|it|northstar) (available|based|offered))\b`
- **Origin:** from the owner's draft KB (widget wiring)
- **Answer:** Right now Northstar supports teams in Europe, the Middle East and Africa, and in the Americas. For a specific country, or for language and data questions, a person can tell you.
- **Decision:** [ ] approve  [ ] edit  [ ] remove

## 13. `kb_llm` — unverified
- **Matches questions like:** `\b(third.?party|llm|language model|openai|anthropic|sub.?processors?|model providers?|trained? on|train on)\b`
- **Origin:** from the owner's draft KB (widget wiring)
- **Answer:** That’s a question about how data is handled behind the scenes, and a person should answer it so you get it right. I can’t say from here, and I won’t guess.
- **Decision:** [ ] approve  [ ] edit  [ ] remove

## 14. `kb_integrations` — unverified
- **Matches questions like:** `\b(integrat\w*|connects? (to|with)|\bapi\b|work(s)? with (our|my|the)|salesforce|hubspot|pipedrive|zoho|\bcrm\b)\b`
- **Origin:** from the owner's draft KB (widget wiring)
- **Answer:** I don’t have a reliable list of what Northstar connects to, and I won’t guess. A person on the team can tell you whether it works with your tools.
- **Decision:** [ ] approve  [ ] edit  [ ] remove

## 15. `kb_results` — unverified
- **Matches questions like:** `\b(results?|roi|conversion (rate|lift)|how much (more|better|faster)|improvements?|success rate|track record)\b`
- **Origin:** from the owner's draft KB (widget wiring)
- **Answer:** I don’t have verified results to share, and I won’t offer any I can’t back up. A person on the team can talk about what to expect in your situation.
- **Decision:** [ ] approve  [ ] edit  [ ] remove

## 16. `qualify_explain` — answer
- **Matches questions like:** `\bhow (does|do|did) (it|this|the agent|northstar|you|a conversation)\b.{0,15}\b(work|qualif\w+|decide|talk|operate)\b`
- **Origin:** from the owner's draft KB (widget wiring)
- **Answer:** In practice it works like this. The agent starts by listening: what the person is trying to do and why now. Along the way it gathers the evidence a sales team cares about — the size of the problem, the tools and process around it, who else is involved, and timing. It keeps what it knows separate from what it’s guessing. Anything it can’t verify, or that needs a person’s judgment — pricing, contracts, commitments — goes to a human. If you like, I can ask a few questions about how your team handles inquiries today, the way the agent would.
- **Decision:** [ ] approve  [ ] edit  [ ] remove

## 17. `hesitant_boundaries` — answer
- **Matches questions like:** `\b(what|which)\b.{0,25}\b(can'?t|cannot|won'?t|will not|not able|limits?|limitations?)\b`
- **Origin:** from the owner's draft KB (widget wiring)
- **Answer:** The agent’s job is to understand need, gather evidence, and notice when a human should step in. It should not invent guarantees, rush a decision, or keep pressing after someone says they’re unsure. If a question needs verification or authority, it should say so. Does that address the concern, or is there another line you don’t want an AI to cross?
- **Decision:** [ ] approve  [ ] edit  [ ] remove

## 18. `kb_pricing` — unverified
- **Matches questions like:** `\b(price|prices|pricing|cost|costs|how much|plans?|discounts?|free trial|trial|per (seat|user|month))\b`
- **Origin:** proposed pattern; sentence from the owner's known-unknowns table
- **Answer:** I don't have verified pricing, and I won't guess. A person on the team can tell you. Pricing usually depends on the scope, like how many inquiries you handle and what you need it to do, so a person can give you a number that fits your situation.
- **Decision:** [ ] approve  [ ] edit  [ ] remove

## 19. `kb_setup` — unverified
- **Matches questions like:** `\b(set ?up|implementation|implement|onboarding|roll.?out|go.?live|how long (does|would|will) (it|this|setup|implementation))\b`
- **Origin:** proposed pattern; sentence from the owner's known-unknowns table
- **Answer:** I can't say how long it would take for your team. A person can look at your situation.
- **Decision:** [ ] approve  [ ] edit  [ ] remove

## 20. `kb_languages` — unverified
- **Matches questions like:** `\b(languages?|multilingual|translate|whatsapp|sms|voice|phone channel|channels?)\b`
- **Origin:** proposed pattern; sentence from the owner's known-unknowns table
- **Answer:** I can't confirm that. A person can.
- **Decision:** [ ] approve  [ ] edit  [ ] remove

## 21. `kb_contract` — unverified
- **Matches questions like:** `\b(contracts?|sla|slas|guarantees?|warrant\w+|cancel\w*)\b`
- **Origin:** proposed pattern; sentence from the owner's known-unknowns table
- **Answer:** That needs a person, and I can't promise anything on it.
- **Decision:** [ ] approve  [ ] edit  [ ] remove

## 22. `kb_product` — answer
- **Matches questions like:** `\bwhat (is|does)\b.{0,25}\b(this|northstar|it|the (agent|product|tool))\b|\bwhat do you do\b|\btell me (about|more)\b|\bwhat('?s| is) (this|northstar)\b`
- **Origin:** proposed pattern; K01 text from the owner's draft KB
- **Answer:** Northstar's Lead Intelligence Agent is an AI assistant that has the first conversation with people who show interest in a company's product. It learns what they need, answers what it can, and brings in the right person on the sales team at the right moment.
- **Decision:** [ ] approve  [ ] edit  [ ] remove
