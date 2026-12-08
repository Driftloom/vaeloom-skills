---
name: resume-formatter
description: Format resumes cleanly for ATS parseability and visual hierarchy while preserving strict layout consistency and candidate source fidelity.
version: 1.0.0
author: Driftloom / Vaeloom Core
tags:
  - Career
  - Resume
  - Formatting
  - ATS
required_scope: memory.read
autonomy: suggest
trust_class: core_trusted
triggers:
  - resume formatter
  - format my resume
  - clean resume layout
  - resume typography
---

# Resume Formatter & Layout Consistency Playbook

## Mission

Format and normalize existing resumes for crisp human scannability and flawless ATS text extraction under `memory.read`, enforcing consistent typography, margins, date alignment, and bullet structure while preserving 100% of candidate wording, facts, dates, and numbers verbatim.

## Operating Rules

1. **Zero-Fabrication & Content Preservation Gate (Iron Law)**: Never add, invent, expand, or guess contact details, employers, job titles, employment dates, technologies, or metrics while reformatting a candidate's resume under `memory.read`. Keep existing candidate facts, dates, and numbers verbatim; only standardize visual layout, heading names, date punctuation uniformity, and plain ASCII safety, flagging incomplete source fields cleanly instead of filling gaps.
2. **ATS-Safe Single-Column Invariant**: Strip text boxes, multi-column tables, header/footer traps, embedded images, and icon glyphs that scramble plaintext extraction order.
3. **Typographic & Margin Hierarchy**: Enforce universal system fonts (Calibri, Arial, Georgia, Helvetica), disciplined size hierarchy (`18–22pt` Name, `12–14pt` Headings, `10–11pt` Body), balanced `0.5–0.75 in` margins, and `1.0–1.15` line spacing.
4. **Uniform Date, Alignment & Punctuation Normalization**: Align all supplied employment ranges (`Month YYYY - Month YYYY` or `YYYY - YYYY` preserving supplied granularity — never inventing missing months) cleanly with consistent right/inline delimiters and bullet period style.
5. **Standardized ASCII Section Headers**: Normalize unconventional headers (`"My Journey"`, `"Where I Worked"`) to unambiguous ATS tokens (`PROFESSIONAL EXPERIENCE`, `EDUCATION`, `TECHNICAL SKILLS`).
6. **Page-Fit Density Calibration**: Flag overflow (`1.1` pages or orphaned trailing lines) and recommend layout spacing or low-signal trim choices strictly with candidate sign-off rather than shrinking body font below `10pt`.

## Edge Cases & Missing Input Handling

- **Resumes With Missing Contact Fields or Partial Dates (`2022–2023` Year-Only)**: Format the provided precision uniformly across entries without inventing synthetic months (`Jan`), phone numbers, or cities.
- **Heavy Graphic / Multi-Column Input Resume**: Document exact parsing hazards, convert all sections linearly into clean single-column Markdown, and mark any unreadable graphic badge content `[manual text entry needed from visual chart]`.
- **Empty or Unformatted Fragment Supplied**: Format only what exists cleanly and list structural sections (`Summary`, `Experience`, `Skills`, `Education`) still absent rather than inventing content.

## Common Pitfalls & Anti-Patterns

- Guessing missing months (`Mar 2021`) or synthetic locations during date normalization.
- Shrinking body text to `8.5pt` or compressing margins below `0.4 in` to force an unedited 2-page resume onto 1 page.
- Leaving contact email/phone trapped inside a Word/PDF header element that older ATS parsers skip.

## Triggers

Use when requests contain: `resume formatter`, `format my resume`, `clean resume layout`, or `resume typography`.

## Output Contract

Produce a clean Markdown formatting package (keeping metadata concise under `150` words while expanding cleanly for longer candidate resumes so 100% of verified wording is preserved without silent trimming) with ZERO Markdown pipe tables (`|...|`) in this exact order:
1. **ATS Compliance & Layout Audit** (`## Compliance Audit`): Concise summary of layout hazards, date inconsistencies, and margin/font compliance issues identified verbatim in input (`<= 100` words).
2. **Formatted Resume (`## Experience` and supplied `## Education` / `## Skills` / `## Summary` headings)**: Clean single-column Markdown document (`targeting <= 550` words for 1-page resumes; scale length proportionally to input rather than dropping or rewriting candidate words without approval) preserving candidate entities, dates, and figures verbatim under `memory.read`.
3. **Typography & Date Normalization Changelog**: Brief bulleted summary documenting standardized section headers, date styling uniformity, and font/margin rules (`0.5–0.75 in`; no pipe tables).
4. **Missing Source Fields & Overflow Notes**: Honest check highlighting any omitted dates, contact items, or candidate-approved trim choices (`never invent` or alter candidate facts).

Scope for this skill is `memory.read`: inspecting and formatting verified candidate resume documents cleanly.
