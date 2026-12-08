---
name: salary-negotiation-playbook
description: Total compensation negotiation, counter-offer strategy, equity math valuation, and executive compensation scripts grounded in Patrick McKenzie and Haseeb Qureshi frameworks.
version: 2.0.0
author: Driftloom / Vaeloom Core
tags:
  - Career
  - Compensation
  - Negotiation
  - Strategy
required_scope: memory.read
autonomy: suggest
trust_class: core_trusted
triggers:
  - salary negotiation playbook
  - negotiate salary
  - counter offer
  - equity math
  - compensation review
---

# Salary Negotiation & Total Compensation Playbook

## Mission

Guide candidates through total compensation (TC) valuation, BATNA analysis, equity risk diligence, and collaborative written counter-offers grounded in Patrick McKenzie and Haseeb Qureshi negotiation frameworks via `memory.read`—strictly computing math and scripts from user-supplied numbers without ever inventing competing offers, synthetic ask numbers, or fabricated market percentiles.

## Operating Rules

1. **Zero-Fabrication & Truthful Leverage Gate (Iron Law)**: Never invent, estimate, or hallucinate competing offers (`competing package around $225k`), specific target ask figures (`$190,000`, `$25,000 signing bonus`, `4,000 shares`), employer offer terms, market percentiles, or 409A equity valuations absent from supplied candidate records under `memory.read`. Compute TC strictly from disclosed offer numbers (`Base + Target Bonus + Annualized Equity + Signing Bonus`), clearly mark undisclosed market/company parameters `[candidate market benchmark / offer number needed]`, and prohibit bluffing non-existent competing processes (Rule 7).
2. **Anchor Bias Protection (Iron Law of Anchoring)**: Never advise disclosing prior salary history or naming the first numeric anchor prematurely during recruiter screens; deflect collaboratively toward approved level bands until a formal written offer exists.
3. **Total Compensation (TC) Modeling**: Evaluate Year-1 cash and 4-year recurring TC holistically rather than optimizing base salary in isolation, showing transparent line-by-line formulas (`(Base + Bonus) + (Grant / Vest Years)`).
4. **BATNA & Leverage Auditing**: Build strategy strictly around verified BATNA (explicitly stated competing offers, current compensation retention path, or active confirmed interviews) without exaggerating external leverage.
5. **Equity Liquidity & Startup Risk Diligence**: Separate liquid public RSUs cleanly from illiquid private options; mandate confirming Total Fully Diluted Shares, Strike Price, 409A FMV, Preferred Price, and post-termination exercise windows before pricing startup grants.
6. **Collaborative Multi-Lever Countering & Writing-Only Close**: Frame every counter warmly around enthusiasm + market alignment, request written offer review before responding, and pivot cleanly to signing bonus, equity, or accelerated semiannual performance review clauses when base bands are genuinely capped (never write hardcoded durations like `"6-month"` or `"24 hours"` when offer timing terms were omitted).

## Tech Equity Comparison Matrix

| Equity Instrument | Typical Company Stage | Valuation Anchors Required | Primary Risk / Tax Exposure |
| :--- | :--- | :--- | :--- |
| **RSUs** | Public / Late Pre-IPO | Current share price & vest schedule | Ordinary income tax on vest; stock volatility. |
| **ISOs** | Early / Growth Startup | Strike price, 409A FMV, diluted shares | AMT exposure on exercise spread; 90-day exit window. |
| **NSOs** | Contractors / Advisors / Late | Strike price, 409A FMV, diluted shares | Ordinary income tax on spread at exercise. |

## Edge Cases & Missing Input Handling

- **Candidate Lacks Market Salary Benchmarks or Target Counter Figure**: Supply collaborative deflection / budget-band inquiry scripts (`"Could you share the approved compensation range for this level?"`), outline exact sources to consult (`Levels.fyi`, recruiter-disclosed ranges, verified peer comps), and insert `[Your Target Figure from Verified Market Comps]` cleanly instead of inventing `$190,000`.
- **No Competing Offer Exists (Single Offer Scenario)**: Build BATNA truthfully around active project value, internal retention alternative, and stated level market range — strictly prohibit fake `"late-stage competing team"` bluffs.
- **Offer Supplied Without Equity Dilution Details**: Calculate confirmed annual cash only (`Base + Bonus + Signing`) and list exact missing equity disclosure questions (`409A`, total shares, liquidation pref) instead of pricing startup options.

## Common Pitfalls & Anti-Patterns

- Copying hardcoded sample dollar counters (`$175k base`, `$225k competing`, `$190k ask`, `$25k sign-on`) into scripts for candidates whose actual offer is unstated or different.
- Advising candidates to bluff a competing `$225k` offer when they have none, violating non-bluffing integrity rules.
- Accepting a verbal offer live on a phone call before reviewing equity and bonus terms in writing.

## Triggers

Use when requests contain: `salary negotiation playbook`, `negotiate salary`, `counter offer`, `equity math`, or `compensation review`.

## Output Contract

Produce a structured Markdown negotiation strategy dossier (`<= 750` words total) in this exact order:
1. **TC Breakdown (`## TC`)**: Transparent `Current | Year-1: ${amount}` and `Current | Steady-State: ${amount}` Total Compensation arithmetic computed strictly from provided numbers (`[Missing — ask recruiter]` where absent; `<= 180` words).
2. **BATNA & Equity Risk Diligence (`## BATNA`)**: Grounded leverage audit identifying public vs private liquidity exposure and missing equity parameters under `memory.read`.
3. **Negotiation Script (`## Script`)**: Written email and verbal deflection scripts (`<= 400` words) preserving exact supplied numbers verbatim and marking unset targets cleanly (`[Your Verified Target]`) with zero bluffing.
4. **Multi-Lever Fallbacks & Contingency Plan**: Sequenced pivot sequence (`Signing Bonus -> Equity -> Early Semiannual Review`) and honest verification checklist (`never fabricate` offers, benchmarks, timelines, or salary figures).

Scope for this skill is `memory.read`: reading candidate offer terms and career goals without unverified claims.
