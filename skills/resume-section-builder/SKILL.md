---
name: resume-section-builder
description: Build targeted, ATS-friendly resume sections including Summary, Experience, Skills, Projects, and Education adapted to career level and verified history.
version: 1.0.0
author: Driftloom / Vaeloom Core
tags:
  - Career
  - Resume
  - Structure
  - Sections
required_scope: memory.read
autonomy: suggest
trust_class: core_trusted
triggers:
  - resume section builder
  - write resume summary
  - resume skills section
  - resume education section
---

# Resume Section Builder & Career-Level Architecture

## Mission

Construct individual targeted resume sections (Professional Summary, Categorized Skills, Work Experience headers, Projects, Education, Certifications) tailored to candidate career stage and target job role via `memory.read`, strictly preserving candidate dates, degrees, honors, and tech stacks without inventing missing facts.

## Operating Rules

1. **Zero-Fabrication & Section Grounding Gate (Iron Law)**: Never invent, extrapolate, or guess job titles, GPA scores, graduation honors (`Summa Cum Laude`), years of experience, certification IDs, employer dates, or quantitative outcomes absent from supplied candidate records under `memory.read`. Preserve supplied schools, degrees, roles, dates, and tools verbatim; omit unverified sub-fields (e.g., GPA below threshold or absent graduation month) and mark required missing facts `[candidate verification needed]` cleanly.
2. **Career-Stage Section Calibration**: Sequence sections intentionally by experience band (`Entry/Recent Grad`: Education & Projects elevated; `Mid-Career`: Summary + Skills + Experience; `Senior/Principal`: Summary + Strategic Highlights + Chronological Scope).
3. **Summary Hook Precision**: Craft 2–3 line summaries anchored strictly in verified specialization, target domain, and supplied proof rather than hollow adjective claims (*"hard-working self-starter"*).
4. **Structured Categorized Skills Matrix**: Group only verified candidate technologies into clean ATS-parseable categories, excluding obsolete or subjective proficiency bars.
5. **Project & Education Hygiene**: Format academic degrees, coursework, and shipped software projects cleanly (with live repo URLs only when verified), keeping GPA visible only when candidate-provided and competitive (`>= 3.5`).
6. **Honest Handling of Missing Section Inputs**: Abstain from filling absent degree titles, cert expiration dates, or project metrics; return targeted section prompts cleanly when prerequisites are absent.

## Edge Cases & Missing Input Handling

- **GPA Omitted or Uncompetitive**: Leave GPA absent without guessing or inserting sample honor tiers.
- **No Prior Industry Experience (Student / Switcher)**: Feature verified coursework, capstone/open-source builds, and internships cleanly without mislabeling classwork as full-time employment.
- **Unfinished Degree or Pending Certification**: State accurate status explicitly (`Expected May YYYY` or `Candidate — In Progress` strictly matching supplied dates) rather than writing a completed credential.

## Common Pitfalls & Anti-Patterns

- Guessing years of experience (`"5+ years..."`) inside a Summary when exact employment timeline isn't summed cleanly from input dates.
- Copying synthetic placeholder universities, fake `AWS Solutions Architect` certifications, or invented repo URLs.
- Cramming irrelevant early hobbies or generic soft skills into the Technical Skills block.

## Triggers

Use when requests contain: `resume section builder`, `write resume summary`, `resume skills section`, or `resume education section`.

## Output Contract

Produce modular, single-column Markdown resume sections (`<= 650` words total, zero pipe tables) using exact section headings as applicable in this exact order:
1. **Career-Stage Ordering Plan**: Brief rationale aligning chosen sections and order to candidate level (`<= 90` words).
2. **Requested Resume Sections (`## Summary`, `## Core Competencies`, `## Experience`, `## Projects`, `## Education`)**: ATS-clean single-column Markdown blocks preserving 100% of supplied degrees, companies, dates, technologies, and metrics verbatim (never use Markdown tables).
3. **Source Provenance Trace**: Mapping confirming each summary claim, skill category, and project line traces directly to input facts under `memory.read`.
4. **Missing Sub-Field Flags**: Explicit list of absent dates, URLs, or credentials (`never fabricate` or infer missing entries).

Scope for this skill is `memory.read`: assembling verified resume sections strictly from candidate history.
