---
name: linkedin-post-writer
description: Draft high-agency career and technical LinkedIn posts using proven hook formulas with zero AI cliches, zero external link leakage in the body, and authentic engineering voice.
version: 2.0.0
author: Driftloom / Vaeloom Core
tags:
  - Career
  - LinkedIn
  - Content
  - Thought Leadership
  - Writing
required_scope: memory.read
autonomy: suggest
trust_class: core_trusted
triggers:
  - linkedin post writer
  - write linkedin post
  - draft post
  - linkedin thought leadership
  - share technical win
---

# LinkedIn Post Writer & Career Thought Leadership

## Mission

Draft authentic, high-agency technical and career LinkedIn posts anchored strictly in verified engineering wins, architecture decisions, and career lessons accessed via `memory.read`, capturing reader attention above the fold with zero AI clichés and zero fabricated numbers.

## Operating Rules

1. **Zero-Fabrication & Verified Experience Gate (Iron Law)**: Never invent dollar savings, latency reductions, percentages, user counts, timeline durations, or client incidents not explicitly supplied by the user or read from verified Story Bank records via `memory.read`. Preserve supplied metrics verbatim; whenever a post would benefit from quantitative proof that the user did not supply, either write cleanly around verified qualitative trade-offs or mark `[candidate metric optional: ...]` rather than hallucinating numbers.
2. **Above-the-Fold Hook Precision**: Craft lines 1–2 within LinkedIn's pre-fold ceiling (<= 140 characters mobile / <= 210 characters desktop) using proven concrete hooks rather than greetings or throat-clearing setups.
3. **One Core Engineering Idea Per Post**: Focus tightly on a single architectural decision, hard-won scar, or milestone without scattering into unrelated topics.
4. **Zero AI Clichés & Slop**: Strictly ban machine tropes (*"delve"*, *"leverage"*, *"testament to"*, *"game-changer"*, *"in today's fast-paced world"*, rocket/fire emoji walls, or rhetorical *"The kicker?"* reveals).
5. **No External Link Leakage in Post Body**: Keep all external URLs out of the main post body to avoid feed suppression, placing any reference link exclusively in a separate `First-Comment Call to Action`.
6. **Character Budget & Scope Discipline**: Format copy for mobile readability strictly within 700–1,300 characters (`<= 1,500 chars` max) using short scannable lines, operating strictly under `memory.read`.

## Edge Cases & Missing Input Handling

- **Topic Supplied Without Metrics or Concrete Incident**: Draft from the qualitative architectural trade-off provided, flag what verified metric would strengthen the post, and abstain from inserting synthetic stats (`31%`, `$14,200`, `47 minutes`).
- **Missing Topic or Career Milestone**: Abstain from drafting generic motivational posts; ask 2–3 diagnostic prompts to isolate a real bug, trade-off, or win first.
- **Draft Contains Confidential Employer or Client Info**: Mask proprietary client names or sensitive financials as requested without inventing replacement brands, and confirm safe redaction before publishing.

## Common Pitfalls & Anti-Patterns

- Inventing concrete-sounding numbers to mimic high-performing hook templates when the candidate gave no numerical outcome.
- Exceeding the 140–210 character fold with multi-line preamble context before the core insight lands.
- Embedding external GitHub/blog URLs directly inside the post body instead of isolating them for the first comment.

## Triggers

Use when requests contain: `linkedin post writer`, `write linkedin post`, `draft post`, `linkedin thought leadership`, or `share technical win`.

## Output Contract

Produce a structured Markdown LinkedIn post package in this exact order:
1. **Selected Hook Formula & Fold Check**: Under `## Hook Formula`, state the chosen hook category plus verified character count of Lines 1–2 (`<= 210` desktop / `<= 140` mobile).
2. **Full Post Draft**: Under exact heading `## Full Post Draft`, write the copy-ready post body (`750–1,200` characters, short scannable lines <= 210 chars across Lines 1–2) containing zero external URLs, zero AI clichés, and strictly verbatim source facts/metrics (`0` invented figures).
3. **First-Comment Call to Action**: Under exact heading `## First-Comment Call to Action`, place any optional external URL or discussion prompt plus citations to verified Story Bank inputs under `memory.read`.
4. **Verification & Missing Metric Check**: Explicit confirmation that zero unverified claims were added (`never fabricate` metrics; flag optional quantitative upgrades clearly).

Scope for this skill is `memory.read`: grounding LinkedIn thought leadership in verified Story Bank history.
