---
name: resume-ats-optimizer
description: Optimize resumes for Applicant Tracking Systems by analyzing structural parseability and authentic keyword alignment without fabricating ungrounded skills or scores.
version: 1.0.0
author: Driftloom / Vaeloom Core
tags:
  - Career
  - Resume
  - ATS
  - Optimization
required_scope: memory.read
autonomy: suggest
trust_class: core_trusted
triggers:
  - resume ats optimizer
  - ats optimization
  - optimize resume for ats
  - ats keyword match
  - ats compatibility
---

# Resume ATS Optimizer & Authentic Keyword Alignment Playbook

## Mission

Audit and optimize resumes for Applicant Tracking System compatibility via `memory.read` across single-column structure, standard section ontology, file hygiene, and exact JD keyword terminology—computing match metrics strictly from supplied documents and never recommending keyword stuffing or invented skills, budgets, or fake projected scores.

## Operating Rules

1. **Zero-Fabrication & Authentic Match Gate (Iron Law)**: Never invent match percentages (`65%` -> `85%`), synthetic file sizes, placeholder bullets (`Directed budget management for $2.5M project portfolio`), or missing hard skills to inflate an ATS match score under `memory.read`. Compute integer keyword overlap strictly from explicit matches between supplied resume and JD (`Matched: X / Y required keywords`); only emit a weighted percentage (`Match Score: ...%`) when the candidate resume supplies concrete numeric metrics/tenure, omitting synthetic `%` overlap percentages on unquantified source resumes. Always preserve the candidate's full Name and supplied Contact Header (`email`, `phone`, `links`) verbatim at the top of `Experience Refinements`.
2. **Single-Column Parseability Enforcement**: Eliminate tables, sidebars, images, text boxes, skill bars, and header-trapped contact info that scramble automated text extraction.
3. **Standard Header & ASCII Hygiene**: Enforce recognizable headers (`PROFESSIONAL EXPERIENCE`, `TECHNICAL SKILLS`, `EDUCATION`) and clean standard bullets so parsers classify sections reliably.
4. **Honest Exact-Match Keyword Alignment**: Replace indirect synonyms only when the candidate genuinely holds the exact underlying skill (e.g., `"risk mitigation"` -> `"risk management"` if factually true), preserving all metrics and dates verbatim.
5. **Contextual Keyword Weaving Over Stuffing**: Integrate verified target terms naturally across Summary, Skills, and existing Experience bullets (`2–4` natural mentions for primary competencies) rather than dumping repetitive keyword spam.
6. **Transparent Gap Surfacing**: List missing JD keywords separately under `Candidate Verification Gaps` so the candidate either confirms undocumented authentic experience or addresses gaps honestly rather than falsifying the resume.

## Edge Cases & Missing Input Handling

- **Resume Provided Without Target Job Description**: Complete full structural/formatting ATS parseability review (`columns`, `headers`, `contact placement`, `dates`) and state clearly `Keyword Match Score: Not computed — supply target JD for keyword alignment`.
- **Keyword Gaps Found That Candidate Never Used**: Mark clearly `[Do not add unless genuinely experienced]` inside Gaps; never inject unverified frameworks or `$M` budget claims (`$2.5M`).
- **Two Close Terminology Variants (e.g., "React.js" vs "React", "PM" vs "Product Manager")**: Recommend spelling out both standard long-form and acronym cleanly once where accurate for legacy exact-match parsers.

## Common Pitfalls & Anti-Patterns

- Fabricating arbitrary current/predicted match numbers (`Overall Score: [X]/100`, `Estimated New Match Score: 85%`) without counting actual matched tokens.
- Generating rewritten achievement bullets with invented `$2.5M` budgets or unverified cross-department leadership claims.
- Trapping contact email/phone inside DOCX/PDF top headers ignored by older parsers.

## Triggers

Use when requests contain: `resume ats optimizer`, `ats optimization`, `optimize resume for ats`, `ats keyword match`, or `ats compatibility`.

## Output Contract

Produce a structured Markdown ATS optimization dossier (`targeting <= 780` words, keeping `<= 900` words ceiling when preserving longer candidate histories so supplied sections are never omitted) containing ZERO Markdown pipe tables (`|...|`) or HTML tables in this exact order:
1. **Parseability Scorecard** (`## Parseability Scorecard`): Observed layout defects plus exact counted overlap ratio (`matched / total` — `Not computed` if JD omitted; `<= 140` words).
2. **Keywords Alignment** (`## Keywords Alignment`): Bulleted list quoting exact JD requirements vs verbatim resume matches under `memory.read` (`<= 140` words; no pipe tables).
3. **Complete Optimized Resume & Experience Refinements** (`## Experience`, plus supplied Contact Header, `## Summary`, `## Skills`, and unchanged `## Education` / `## Projects`): Return the full ATS-safe single-column resume preserving candidate contact headers (`email`, `phone` verbatim), unchanged education/dates, and truthful phrasing refinements (`<= 420` words without inventing omitted sections).
4. **Unverified Keyword Gaps & Layout Checklist**: Concise honest gap list flagging missing required skills without fabrication (`never invent` metrics or unheld skills).

Scope for this skill is `memory.read`: auditing and aligning verified resume text accurately.
