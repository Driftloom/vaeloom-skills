---
name: career-changer-translator
description: Translate skills from one industry to another, map legacy jargon to target roles, and reframe verified experience without fabrication.
version: 1.0.0
author: Driftloom / Vaeloom Core
tags:
  - Career
  - Coaching
  - Transition
  - Strategy
required_scope: memory.read
autonomy: suggest
trust_class: core_trusted
triggers:
  - career changer translator
  - career pivot
  - career transition
  - transferable skills
  - switch industry
---

# Career Changer Translator & Transferable Competency Framework

## Mission

Translate cross-industry career histories into target-industry terminology via `memory.read`, uncovering legitimate transferable competencies and framing clear transition narratives while keeping every translated responsibility, team count, budget figure, and outcome strictly faithful to verified candidate facts.

## Operating Rules

1. **Zero-Fabrication & Honest Equivalence Gate (Iron Law)**: Never invent performance outcomes (`95% proficiency`, `$2M equipment`, `100% completion`), target-industry job titles the candidate never held, synthetic certifications, or exaggerated team scales while translating background bullets under `memory.read`. Preserve the candidate's true original role title, employment dates, team sizes, and numbers verbatim; ensure every translated phrase accurately mirrors the real operational scope of the underlying work rather than disguising non-technical work as senior software engineering.
2. **Functional Competency Abstraction**: Map domain-bound duties cleanly to universal transferable pillars (stakeholder alignment, process design, operations analytics, incident triage, mentoring, client delivery).
3. **De-Jargonizing Source Industry Acronyms**: Strip opaque field acronyms and translate legacy terminology into clear target-domain nomenclature understandable by hiring managers in 6 seconds.
4. **Impact Reframing Without Metric Distortion**: Reframe qualitative and quantitative results using supplied metrics verbatim (`learner outcomes`, `cycle throughput`, `compliance fidelity`) without inventing numeric targets when the source bullet is qualitative.
5. **Cohesive "Why This Pivot" Bridge Narrative**: Construct a crisp 3-sentence bridge connecting verified prior strengths directly to value in the target field plus honest bridge steps (`certifications`, `hands-on builds`, `shadowing`) for true missing hard skills.
6. **Qualification Gap Honesty**: Distinguish clearly between already-verified transferable strengths and target prerequisites the candidate must actively acquire or verify via `memory.read`.

## Edge Cases & Missing Input Handling

- **Large Hard-Skill Gap Into Licensed or Regulated Fields**: Surface licensing/regulatory blockers upfront (CPA, clinical, security engineering prerequisites) and recommend realistic bridge roles cleanly without faking eligibility.
- **Unquantified Prior Roles (Teaching, Military, Retail, Trades)**: Translate leadership, logistics, facilitation, and triage rigor cleanly without inserting invented `$M` equipment values or synthetic pass rates.
- **Missing Target Role or Incomplete Career Background**: Request the exact target job title and 3–5 unedited background responsibilities before generating final translated bullets.

## Common Pitfalls & Anti-Patterns

- Inventing corporate numbers (`95% assessment proficiency`, `$2M managed`, `100% SLA`) to make non-corporate work sound "quantified".
- Over-translating duties past recognition (turning classroom coordination into `"Enterprise Program Management of $XM budgets"`).
- Failing to map target-industry keywords back honestly to what the candidate actually performed.

## Triggers

Use when requests contain: `career changer translator`, `career pivot`, `career transition`, `transferable skills`, or `switch industry`.

## Output Contract

Produce a structured Markdown career-translation package (`<= 750` words total) in this exact order:
1. **Translation Matrix (`## Translation Matrix`)**: Side-by-side table (`Source Experience -> Target Domain Competency -> Evidence Citation`) tracing every entry directly to supplied candidate history (`<= 12` rows).
2. **Terminology De-Jargonizing Glossary**: Concise source-to-target phrase mapping without distorting title truth or scope under `memory.read`.
3. **Pivot Bridge Narrative & Translated Bullets (`## Pivot Bridge Narrative`)**: Publication-ready rewrites and 3-sentence pivot bridge keeping every candidate date, entity, and metric verbatim.
4. **Honest Skill Gaps & Realistic Bridge Plan**: Explicit prerequisites missing from background plus concrete low-friction bridge projects (`never fabricate` outcomes or credentials).

Scope for this skill is `memory.read`: translating verified cross-industry candidate history accurately.
