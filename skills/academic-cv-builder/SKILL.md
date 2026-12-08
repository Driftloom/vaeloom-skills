---
name: academic-cv-builder
description: Format CVs for academic faculty, postdoc, and research positions with verified publications, grants, teaching, and service records.
version: 1.0.0
author: Driftloom / Vaeloom Core
tags:
  - Career
  - Resume
  - Academic
  - CV
  - Writing
required_scope: memory.read
autonomy: suggest
trust_class: core_trusted
triggers:
  - academic cv builder
  - academic cv
  - curriculum vitae
  - faculty application
  - research cv
  - postdoc cv
---

# Academic CV Builder & Scholarly Dossier Architecture

## Mission

Structure and format comprehensive Curriculum Vitae (CV) documents for academic faculty, postdoc, and research applications across research and teaching institutions via `memory.read`, keeping every publication citation, ORCID, grant dollar amount, course code, dissertation title, and committee record strictly true to verified candidate input.

## Operating Rules

1. **Zero-Fabrication & Scholarly Record Integrity (Iron Law)**: Never invent, embellish, or extrapolate publication citations, journal venues, DOIs, ORCID IDs, grant award numbers, dollar amounts, course numbers, enrollment sizes, dissertation titles, advisor names, or phone/email details absent from verified candidate records under `memory.read`. Preserve author order, years, grant roles (`PI`/`Co-PI`), and numbers verbatim; omit absent metadata fields or flag `[candidate verification needed]` rather than inserting placeholder grants (`$2.5M NIH R01`) or synthetic ORCID (`0000-0000-...`) IDs.
2. **Unabridged Comprehensive Ordering**: Prioritize sections by target position (`Research/Tenure-Track`: Education -> Appointments -> Publications -> Grants; `Teaching`: Education -> Teaching -> Mentoring -> Publications) without forcing industry 1–2 page truncation.
3. **Consistent Disciplinary Citation Style**: Format every supplied publication under one declared style (APA, IEEE, Chicago, or MLA), categorizing Peer-Reviewed Journal Articles, Conference Proceedings, Book Chapters, and Preprints separately.
4. **Author Contribution Transparency**: Bold the candidate's name in every author list and preserve shared first-author or corresponding-author annotations verbatim.
5. **Grant, Award & Course Specificity**: Document funding agencies, grant titles, award amounts, funding periods, PI/co-PI status, and course/supervision counts preserving supplied degree labels (`MS`, `BS`, `PhD`) verbatim alongside counts (`Supervised 6 MS students` — avoid changing `"6 MS"` to `"M.S.: 6"`).
6. **Honest Handling of Unconfirmed or In-Review Work**: Clearly distinguish `In Preparation`, `Under Review`, or `Submitted` items from published work and never fabricate acceptance dates or pending award amounts.

## Edge Cases & Missing Input Handling

- **Missing ORCID, Contact Details, or Advisors**: Omit empty optional lines or label `[ORCID / advisor detail needed]` cleanly; never emit placeholder `(555)` phones or dummy `0000-0000` ORCID strings.
- **Unformatted or Partial Publication List**: Preserve supplied authors/titles/years verbatim, highlight missing citation elements (`[venue/DOI needed for full IEEE citation]`), and abstain from inventing missing co-authors or page numbers.
- **Pending Grants or Early-Career Graduate CVs**: Separate `Pending` from `Awarded` grants accurately and omit empty sections cleanly instead of padding with hypothetical entries.
- **No Scholarly Records Supplied**: Abstain from drafting a fabricated CV under `memory.read`; output a structured academic CV intake checklist instead.

## Common Pitfalls & Anti-Patterns

- Copying template grants (`NIH R01 $2.5M`, `NSF CAREER $650,000`) or fictional advisors (`Dr. Jane Smith`, `BIOL 301`) when candidate inputs omit grants or course codes.
- Mixing MLA and IEEE bibliography formats inside the same `Publications` section.
- Compressing a multi-year academic CV down to an arbitrary 1-page industry resume cap.

## Triggers

Use when requests contain: `academic cv builder`, `academic cv`, `curriculum vitae`, `faculty application`, `research cv`, or `postdoc cv`.

## Output Contract

Produce a structured Markdown academic CV dossier (targeting `<= 820` words for concise/partial dossiers, while expanding cleanly without omitting citations whenever full scholarly inventories exceed compact targets — or splitting cleanly across continuation responses only if output limits apply) in this exact order:
1. **Target Role Ordering Rationale & Citation Standard**: Stated academic track ordering (`Research`, `Teaching`, or `Postdoc`) and chosen disciplinary style (`<= 80` words).
2. **Formatted Academic CV (`## Education`, `## Appointments`, `## Publications`, `## Grants`, `## Teaching`, `## Service`)**: Multi-section Markdown document including every supported or requested section cleanly (`<= 620` words for standard briefs; expand cleanly rather than dropping citations/entries on unabridged records, preserving author positions, dates, grants, and courses verbatim).
3. **Record Provenance & Missing Scholarly Details Checklist**: Explicit audit of absent DOIs, grant IDs, enrollment counts, or pending dates (`never fabricate` missing citations or awards).

Scope for this skill is `memory.read`: structuring verified scholarly records faithfully.
