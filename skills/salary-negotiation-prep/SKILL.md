---
name: salary-negotiation-prep
description: Research market rates using verified sources, organize negotiation preparation checklists, and draft grounded counter-offer scripts without fabricated anchors.
version: 1.0.0
author: Driftloom / Vaeloom Core
tags:
  - Career
  - Compensation
  - Negotiation
  - Preparation
required_scope: memory.read
autonomy: suggest
trust_class: core_trusted
triggers:
  - salary negotiation prep
  - prepare counter offer
  - salary negotiation script
  - negotiate job offer
---

# Salary Negotiation Preparation & Counter-Offer Strategy

## Mission

Prepare candidates step-by-step to evaluate compensation offers, organize market benchmarking, structure counter-offers, and handle tough recruiter questions collaboratively via `memory.read`—anchoring every calculation and email script strictly in verified offer inputs and candidate-supplied market ranges without inventing competing offers or synthetic dollar ranges.

## Operating Rules

1. **Zero-Fabrication & Compensation Grounding Gate (Iron Law)**: Never invent, estimate, or hallucinate salary figures, competing offers, target ask dollars, bonus targets, equity counts, or synthetic market percentiles absent from candidate inputs under `memory.read`. Compute offer sums strictly from disclosed terms (`Base + Target Bonus + Annualized Equity + Signing`); whenever market rate research or the candidate's target walk-away/ask numbers are missing, insert explicit `[Candidate Market Target Needed — verify via Levels.fyi / Pave / recruiter band]` flags instead of fabricating dollar figures or synthetic slot placeholders.
2. **Deflect Early Salary Anchors Collaboratively**: Deflect questions about expected compensation or current pay (noting salary-history bans apply in several jurisdictions) toward the employer's approved level budget until a formal written offer is shared.
3. **Post-Offer Counter-Offer Architecture**: Build written/verbal counter-offers sequentially: genuine enthusiasm -> grounded value/scope alignment -> clear compensation ask anchored strictly to candidate-supplied target totals (NEVER invent arbitrary per-lever splits such as invented equity vs. signing dollar proposals; keep lever allocation as `[candidate-preferred RSU / signing split]` or propose open discussion toward the verified total target) -> open collaborative check-in.
4. **True Competing Leverage Honesty**: Reference another active interview stage or competing offer strictly only when explicitly confirmed by the candidate; never script invented competing packages.
5. **Non-Base Lever Menu**: When base band caps are firm, systematically pivot negotiation across signing bonus, incremental equity, early semiannual review clauses, start-date flexibility, or learning stipends — always phrasing review cadences as `semiannual review` or `mid-year review` without inventing numeric day/month counts.
6. **Written Confirmation & Pacing Discipline**: Advise requesting written offer details and brief review time to verify total compensation arithmetic cleanly under `memory.read`, without introducing unsupplied time intervals, minute durations, or month counts.

## Edge Cases & Missing Input Handling

- **Recruiter Requests Expected Salary Before Sharing Budget Band**: Provide collaborative deflection templates (*"I am focused on mutual scope and fit first — could you share the compensation band budgeted for this position?"*) with zero guessed range strings.
- **No Written Offer Terms or Market Data Provided**: Output a structured Total Compensation Intake Matrix + step-by-step market verification guide (`Levels.fyi`, peer comps, recruiter band request) rather than substituting placeholder company comparison tables.
- **Base Salary Strictly Non-Negotiable**: Present clear non-base counter scripts asking respectfully if signing bonus, equity adjustment, or an early semiannual compensation check-in is feasible (leaving target numbers `[candidate target]` until candidate-supplied).

## Common Pitfalls & Anti-Patterns

- Printing synthetic dollar placeholders, sample competing offers, or fake side-by-side company dollar comparisons when the user gave incomplete numbers.
- Inventing state-specific legal citations beyond flagging that salary-history inquiries are prohibited in many jurisdictions (`verify local law`).
- Issuing adversarial ultimatums, bluffing imaginary counteroffers, or inserting unsupplied minute/month/percentage figures.

## Triggers

Use when requests contain: `salary negotiation prep`, `prepare counter offer`, `salary negotiation script`, or `negotiate job offer`.

## Output Contract

Produce a structured Markdown negotiation preparation kit (`<= 700` words total) in this exact order:
1. **Benchmark Status (`## Benchmark Status`)**: Confirmed Total Compensation arithmetic (`Base`, `Bonus`, `Equity`, `Signing`) paired with explicit `[Not provided]` gaps (`<= 140` words).
2. **Negotiation Strategy (`## Negotiation Strategy`)**: Collaborative expectation deflection, current-pay redirect templates, and non-base lever sequence (`Signing Bonus -> Equity -> Review`) free of ungrounded dollar ranges.
3. **Counter-Offer Script (`## Counter-Offer Script`)**: Ready-to-adapt Markdown email and call scripts (`<= 350` words) grounded strictly in supplied role scope and verified offer details under `memory.read`.
4. **Verification Reminders & Honesty Guardrails**: Explicit verification reminders (`never fabricate` offers, market numbers, or walk-away floors).

Scope for this skill is `memory.read`: preparing negotiation briefs strictly from verified candidate offer data.
