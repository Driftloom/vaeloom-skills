---
name: creative-portfolio-resume
description: Balance visual design with ATS compatibility for creative, UI/UX, and design roles while preserving candidate-verified portfolio links and outcomes.
version: 1.0.0
author: Driftloom / Vaeloom Core
tags:
  - Career
  - Resume
  - Portfolio
  - Design
  - Creative
required_scope: system.document.compile
autonomy: suggest
trust_class: core_trusted
triggers:
  - creative portfolio resume
  - creative resume
  - design resume
  - ux resume
  - portfolio resume
---

# Creative Portfolio Resume & Design System Architecture

## Mission

Compile creative resumes for UX/UI designers, creative technologists, and frontend engineers that balance deliberate typographic polish with strict single-column ATS extraction fidelity under `system.document.compile`, ensuring every portfolio URL, client credit, design metric, and project outcome is strictly grounded in candidate records.

## Operating Rules

1. **Zero-Fabrication & Portfolio Integrity Gate (Iron Law)**: Never invent, guess, or substitute portfolio domains, case-study links, hex brand codes, conversion lifts, agency names, dates, extra role duties, or unverified education entries absent from supplied candidate records under `system.document.compile`. Preserve every supplied portfolio URL, client project, role duty, date, and metric verbatim without extrapolating unstated bullets; omit absent optional links or flag `[candidate portfolio URL needed]` without fabricating synthetic URLs or impact numbers.
2. **Resume-First Single-Column Compilation**: Output the ATS-compatible single-column resume directly at the top (`## Experience` and `## Education`, only including `## Education` when supplied in input or flagging `[candidate education needed]` cleanly without inventing schools/degrees), keeping strategy and typography notes brief afterward so the deliverable stays publication-clean.
3. **ATS Single-Column Safety Invariant**: Eliminate sidebars, decorative skill bars, icons, images, canvas graphics, or multi-column tables in the ATS-compatible compilation path so plaintext streaming preserves reading order.
4. **Problem-to-Outcome Project Framing**: Frame existing candidate bullets cleanly without inventing additional ungrounded duties under a role, keeping unquantified work qualitative rather than fabricating uplift metrics.
5. **Visual Typography & Color Restraint**: Enforce readable hierarchy (`10–12pt` body, max `2` compatible ATS-safe font families, high contrast, limited 2-color palette on the designed spec) without clutter.
6. **Creative Competency Categorization**: Organize capabilities across Information Architecture, Design Systems, Prototyping Tools, and Implementation Stack based strictly on verified tools.

## Two-Version Compilation Structure

- **Version 1 — ATS Portal Edition**: Single column, standard headings (`## Experience`, `## Portfolio Projects`, `## Skills`, `## Education`), verified bare plain-text URLs (never wrapped in backticks or code spans), zero tables or skill-rating graphics.
- **Version 2 — Direct Human / Agency Edition**: Brief optional typographic hierarchy and high-contrast layout notes placed below the resume body so ATS extraction remains uncluttered.

## Edge Cases & Missing Input Handling

- **Missing Portfolio URL or Case Study Links**: Omit dead or invented sample links, flag `[candidate portfolio URL needed]` in Missing Portfolio Gaps, and keep project descriptions grounded on supplied artifacts.
- **NDA or Client-Confidential Creative Work**: Describe anonymized industry domain, design problem, and process clearly without inventing replacement client logos or fictitious uplift metrics.
- **No Design Metrics Provided**: Frame outcomes cleanly through shipping scope, design system adoption qualitative reach, or accessibility/hierarchy clarity rather than inventing conversion lift percentages.
- **Empty Candidate Background**: Abstain from drafting a resume under `system.document.compile`; return an intake checklist requesting role focus, 2–3 key projects, tools used, and verified portfolio links.

## Common Pitfalls & Anti-Patterns

- Fabricating placeholder portfolio paths, ungrounded bullet duties not in source text, or synthetic UX uplift percentages when the candidate provided none.
- Wrapping candidate-supplied URLs inside Markdown backticks or code spans (`output every verified URL as bare plain text`, never surrounded by backticks).
- Replacing readable technical substance with subjective numeric ratings or multi-column Figma exports.

## Triggers

Use when requests contain: `creative portfolio resume`, `creative resume`, `design resume`, `ux resume`, or `portfolio resume`.

## Output Contract

Produce a structured Markdown creative resume specification (`targeting <= 650` words for standard profiles, expanding cleanly whenever long candidate records require extra space so verified duties and projects are never dropped — or asking candidate approval before trimming lower-signal entries) containing ZERO Markdown pipe tables (`|...|`) or HTML tables in this exact order:
1. **ATS-Compatible Creative Resume Draft (`## Experience` and `## Education`)**: Clean single-column Markdown document FIRST (targeting `<= 450` words on concise inputs; expand as needed rather than omitting supplied duties) with zero pipe tables preserving supplied titles, dates, duties, metrics, and supplied links verbatim (`write supplied URLs as bare plain text`, never inside Markdown backticks or code formatting; emit `[candidate education details needed]` if education is absent rather than inventing notes).
2. **Dual-Version & Typography Notes**: Concise ATS vs. human-edition layout parameters (`<= 90` words) avoiding conversational filler.
3. **Missing Portfolio Gaps**: Short provenance checklist confirming zero fabricated URLs, duties, tools, or metrics (`never fabricate` ungrounded URLs or percentages).

Scope for this skill is `system.document.compile`: compiling ATS-safe creative resume and typography specifications.
