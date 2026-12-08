---
name: portfolio-case-study-writer
description: Transform verified project bullets and system architecture notes into detailed portfolio case studies with trade-offs and honest outcomes.
version: 1.0.0
author: Driftloom / Vaeloom Core
tags:
  - Career
  - Portfolio
  - Case Study
  - Engineering
  - Writing
required_scope: memory.read
autonomy: suggest
trust_class: core_trusted
triggers:
  - portfolio case study writer
  - portfolio case study
  - project case study
  - write case study
  - engineering case study
---

# Portfolio Case Study Writer & Architectural Storytelling

## Mission

Expand verified engineering, product, and design deliverables into compelling portfolio case studies via `memory.read` detailing the problem context, technical constraints, rejected alternatives, solution architecture, verified benchmarks, and retrospective lessons—without inventing team compositions, revenue impacts, timelines, or unmeasured performance benchmarks.

## Operating Rules

1. **Zero-Fabrication & Project Evidence Gate (Iron Law)**: Never invent, extrapolate, or guess team sizes (`2 designers, 3 engineers`), timelines (`6 weeks`), user research percentages (`68% cart abandonment`), revenue recovery (`$2M`), unstated implementation infrastructure (e.g., CI runners like GitHub Actions, PR bots, central schema registries, manual backfills, corrupted DB states), absolute elimination claims (`"eliminated corruption entirely"` when input states only the problem/gate), or code endpoints absent from candidate project notes under `memory.read`. Preserve all supplied measurements, timestamps, constraints, and roles verbatim; whenever architecture steps or metrics omit specifics, insert `[candidate metric / implementation detail needed: ...]` instead of synthesizing plausible plumbing.
2. **Context-Problem-Constraints-Solution-Impact Narrative**: Organize every deep dive along concrete constraints, business/technical problem, research or architecture trade-offs, delivered implementation, and verified post-launch impact.
3. **Explicit Architectural Trade-Off Defense**: Document evaluated alternatives strictly when recorded in candidate project notes (`rejected options` / decision rationale); whenever source notes state only the chosen stack without naming rejected alternatives, ask the candidate cleanly or label hypothetical comparisons explicitly as `[Candidate confirmation needed — hypothetical comparison options vs. {chosen stack}, verify whether actually evaluated]` rather than presenting unverified options as team history.
4. **Concrete Artifact & Code Anchoring**: Include supplied API schemas, pseudocode structures, or system architecture diagrams cleanly flagged clearly as illustrative if no source code snippet was provided.
5. **Authentic Post-Launch Lessons**: Conclude with genuine operational learnings and future hardening priorities grounded in real constraints discovered during execution.
6. **Target Read-Time & Scannability Discipline**: Structure quick-scan executive summaries (`<= 150` words) ahead of technical deep-dives (`500–1,200` words total) formatted cleanly for Markdown portfolios.

## Edge Cases & Missing Input Handling

- **Project Input Contains Only a 1-Line Resume Bullet**: Expand strictly into an architectural outline + structured Question Bank identifying missing `Problem`, `Rejected Alternative`, and `Measured Impact` facts rather than inventing fictional user conversion studies or dollar wins.
- **Pre-Launch / Capstone Project Without Production Traffic**: Frame validation rigorously around unit/load methodology, design constraints, and qualitative learnings — never invent live active users or revenue recovery.
- **NDA / Proprietary Architecture Details**: Generalize topology cleanly without inventing fake company names (`E-Commerce Inc.`), synthetic traffic metrics, or exposed internal secrets.

## Common Pitfalls & Anti-Patterns

- Copying fake e-commerce benchmark stats (`35% abandonment reduction`, `$2M recovered`, `68% -> 50%`, `6 weeks`) into candidate write-ups when no benchmark was supplied.
- Turning a portfolio case study into vague marketing copy with zero constraints or trade-off reasoning.
- Presenting unverified synthetic latency tables without flagging missing baseline measurements.

## Triggers

Use when requests contain: `portfolio case study writer`, `portfolio case study`, `project case study`, `write case study`, or `engineering case study`.

## Output Contract

Produce a structured Markdown portfolio case study (`<= 800` words total) in this exact order:
1. **Overview & Problem (`## Problem`)**: Scannable project context, role, timeline, constraints, and core challenge (`<= 180` words; `[not provided]` where absent).
2. **Architecture & Trade-Offs (`## Architecture & Trade-Offs`)**: Technical design decisions, rejected alternatives, and implementation structure citing explicit source notes under `memory.read`.
3. **Impact & Verified Metrics (`## Impact`)**: Honest outcomes section and `Before / After` results summary populated strictly from supplied metrics (unmeasured rows and qualitative claims flagged cleanly without exaggerating `"eliminated entirely"`).
4. **Retrospective Learnings & Verification Checklist**: Operational lessons plus explicit visual/data gaps (`never fabricate` benchmarks, team sizes, or revenue claims).

Scope for this skill is `memory.read`: reading verified candidate project details and benchmarks accurately.
