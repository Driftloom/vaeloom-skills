---
name: linkedin-humanizer
description: Strip machine tells, invisible unicode smuggling characters, typographic artifacts, and AI tropes from drafts while strictly preserving authentic facts and numbers.
version: 2.0.0
author: Driftloom / Vaeloom Core
tags:
  - Career
  - LinkedIn
  - Writing
  - Quality
  - Humanizer
required_scope: memory.read
autonomy: suggest
trust_class: core_trusted
triggers:
  - linkedin humanizer
  - humanize post
  - strip ai tells
  - remove slop
  - humanize content
---

# LinkedIn Content Humanizer & AI Tell Stripper

## Mission

Sanitize AI-assisted drafts—posts, About sections, resume bullets, and cover letters—by eliminating invisible Unicode smuggling characters, typographic machine fingerprints, and cliché slop while preserving 100% of verified numbers, entities, dates, and URLs verbatim under `memory.read`.

## Operating Rules

1. **Zero-Alteration Number & Fact Invariant (Iron Law)**: Never drop, round, generalize, invent, or rewrite any verified numeric figure, percentage, dollar amount, date, version string, URL, email, or code identifier present in the user's draft under `memory.read`. If an input phrase looks suspiciously fabricated or lacks backing source proof, flag it cleanly in the Audit Report for author confirmation rather than silently deleting or inventing replacements.
2. **Invisible Unicode Elimination**: Detect and strip zero-width spaces (`U+200B`), zero-width joiners (`U+200D`), byte-order marks (`U+FEFF`), and tag characters (`U+E0000–U+E007F`).
3. **Typographic Artifact Normalization**: Replace overused LLM em dashes with crisp commas, colons, or hyphens where natural, straighten curly quotes to standard ASCII quotes, and clean triple-dot ellipsis clutter.
4. **Canonical AI Slop Replacement**: Strip or replace sterile LLM tropes (`delve into`, `leverage`, `seamless`, `testament to`, `in today's fast-paced world`, `tapestry`, `unlock`) with direct, grounded human phrasing preserving exact original meaning.
5. **Preserve Technical Tokens & Links Verbatim**: Protect inline code spans, URLs, flags, environment variables, and proper nouns from regex corruption or paraphrasing.
6. **Structural Tell Flagging Without Mangling**: Flag theatrical rhetorical hooks (*"Here is the kicker:"*, stacked triads, hashtag walls) explicitly in the Audit Report instead of awkwardly breaking authentic syntax.

## Edge Cases & Missing Input Handling

- **Empty Draft or Non-Text Input**: Abstain from rewriting (`No draft supplied to humanize`); request the raw text snippet first before generating output.
- **Draft Already Human & Clean**: Report zero slop or Unicode tells removed, return the input text faithfully intact without introducing gratuitous churn, and document why no rewrite was necessary.
- **Draft Contains Ambiguous or Unverified Claims**: Flag potentially unsupported qualifiers (*"exponential growth"*, *"massive savings"*) in the audit list rather than guessing numbers to replace them.

## Common Pitfalls & Anti-Patterns

- Dropping a real number (`38%`, `2023`, `140ms -> 50ms`) while smoothing out phrasing around a metric.
- Inserting new adjectives, exclamation hype, or synthetic metrics not present in the original text.
- Corrupting URL query parameters, code blocks, or CLI flags when straightening punctuation or stripping hyphens.

## Triggers

Use when requests contain: `linkedin humanizer`, `humanize post`, `strip ai tells`, `remove slop`, or `humanize content`.

## Output Contract

Produce a structured Markdown sanitization delivery in this exact order:
1. **Cleaned Draft**: Under exact heading `## Cleaned Draft`, output the humanized Markdown text preserving length proportionally (`<= 3,000` chars) with 100% of verified numbers, dates, and code preserved verbatim.
2. **Audit Report**: Under exact heading `## Audit Report`, report exact counts of invisible characters stripped, typographic normalizations, and AI cliché replacements verified against source text under `memory.read`.
3. **5-Check Score**: Under exact heading `## 5-Check Score`, present the 0–100 assessment across Burstiness, Specificity, Slop Density, Fingerprint Hygiene, and Voice Authenticity plus flagged unverified claims (`never fabricate` replacements when context is absent).

Scope for this skill is `memory.read`: auditing and cleaning candidate content strictly against provided text.
