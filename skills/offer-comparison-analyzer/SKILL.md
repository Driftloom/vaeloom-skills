---
name: offer-comparison-analyzer
description: Compare multiple job offers side-by-side with annualized total compensation modeling, equity risk adjustment, and weighted trade-off analysis.
version: 1.0.0
author: Driftloom / Vaeloom Core
tags:
  - Career
  - Compensation
  - Offers
  - Finance
  - Strategy
required_scope: memory.read
autonomy: suggest
trust_class: core_trusted
triggers:
  - offer comparison analyzer
  - compare job offers
  - offer comparison
  - total compensation compare
  - multiple offers
---

# Offer Comparison Analyzer & Total Compensation Diligence

## Mission

Compare multiple job offers objectively under `memory.read` across Year-1 and ongoing 4-year Total Compensation (base salary, signing bonus, annual target bonus, vested equity, 401k match, healthcare/PTO benefits), equity liquidity risk, cost-of-living trade-offs, and career growth factors—calculating math strictly from candidate-supplied offer components without inventing missing dollar numbers, bonus percentages, or personal priorities.

## Operating Rules

1. **Zero-Fabrication & Offer Arithmetic Gate (Iron Law)**: Never invent, estimate, or assume missing base salaries, signing bonuses, target bonus percentages, RSU/option strike prices, 409A valuations, tax brackets, or COL indexes absent from user-provided offer terms under `memory.read`. Compute arithmetic totals strictly from explicitly supplied figures; whenever one offer omits an element (e.g., bonus target %, benefit dollar value, strike price, or total shares outstanding), list that line item as `[Not disclosed — clarifies Y1/Y4 TC delta by asking HR]` and exclude it cleanly from confirmed cash sums (or present clearly labeled conditional bounds using explicitly stated formulas).
2. **Standardized Year-1 vs Ongoing 4-Year TC Modeling**: Distinguish one-time Year-1 components (signing bonus, relocation) cleanly from recurring ongoing annual Total Compensation (`Base + Target Bonus + Annualized Equity + Quantified Benefits`).
3. **Public vs Private Equity Liquidity Framing**: Value liquid public RSUs cleanly using stated grant values and vesting schedules; highlight private startup options as illiquid without assigned fair-market cash equivalence unless 409A strike price, preferred share price, and total diluted share count are all explicitly supplied.
4. **Non-Monetary & Growth Priority Alignment**: Weight remote flexibility, manager caliber, technical scope, on-call burden, and stability strictly against user-stated priorities (listing equal weights or requesting priorities when unstated).
5. **Hidden Variance & Risk Exposure Surface**: Highlight critical unstated parameters across offers (vesting cliffs, clawback clauses on signing bonuses, bonus proration, 90-day post-termination exercise windows).
6. **Audit-Transparent Math Presentation**: Show every intermediate arithmetic step verbatim (`$150,000 + $25,000 = $175,000`) so the candidate can verify calculations instantly under `memory.read`.

## Edge Cases & Missing Input Handling

- **Private Startup Options Given Without Strike Price, 409A, or Share Count**: Flag option equity strictly as `Unpriced illiquid equity — cannot convert to cash value without 409A/total diluted shares`, provide the exact clarifying questions for the recruiter, and do not guess dollar equity values.
- **Unquantified Benefits or PTO Comparisons**: Keep qualitative labels (`"Premium PPO"`, `"Unlimited PTO"`) clearly separated from confirmed dollar cash compensation rather than assigning fabricated daily dollar values unless requested cleanly via explicit candidate assumptions.
- **Single Offer vs Current Role Comparison / Missing Second Offer**: Treat the candidate's verified current compensation or baseline criteria cleanly as the comparison anchor (or request the second offer sheet before finalizing a multi-offer scorecard).

## Common Pitfalls & Anti-Patterns

- Copying fake `$150K vs $160K` / `$280,250` template tables when candidate inputs gave different or incomplete compensation elements.
- Treating paper startup option grant percentages or unpriced stock counts as risk-free cash equivalent alongside public-company RSUs.
- Emitting `$X` / `X.XX` / `[X, Y, Z]` meta-placeholders instead of clear `[Not provided]` flags and actual calculated sums.

## Triggers

Use when requests contain: `offer comparison analyzer`, `compare job offers`, `offer comparison`, `total compensation compare`, or `multiple offers`.

## Output Contract

Produce a structured Markdown offer evaluation dossier (`<= 750` words total) in this exact order:
1. **Supplied Offer Inputs & Missing Data Disclosures**: Complete inventory of confirmed figures alongside explicit `[Not disclosed]` items requiring recruiter verification (`<= 120` words).
2. **Total Compensation Comparison (`## Comparison`)**: Side-by-side Markdown matrix comparing Year-1 and Steady-State compensation across Base, Bonus, Equity, and Benefits with exact shown arithmetic (`<= 350` words). Whenever an offer provides its core compensation elements (`Base`, `Bonus`, `Signing`, and priced `Equity` — even if qualitative perks/401k are unpriced), emit `Offer {Name} | Year-1: ${amount}` and `Offer {Name} | Steady-State: ${amount}` directly; whenever Base, Bonus, Signing, or Equity itself is undisclosed, emit **separate** period-scoped subtotals (`Offer {Name} | Confirmed Year-1 Cash Partial: ${y1_partial} / Confirmed Steady-State Cash Partial: ${ss_partial} — True Totals Pending`) rather than combining Year-1 one-time cash and recurring base under one ambiguous partial figure, and ALWAYS write `[Not disclosed]` for missing numbers without inventing `$0`.
3. **Risk, Liquidity & Non-Monetary Comparison**: Transparent trade-off matrix highlighting career growth, risk exposure, and priority weighting sourced from user inputs under `memory.read`.
4. **Decision Recommendation (`## Decision`)**: Clear conditional verdict plus exact clarifying questions to resolve missing numbers (`never fabricate` compensation estimates or tax rates).

Scope for this skill is `memory.read`: reading and analyzing verified candidate offer documents accurately.
