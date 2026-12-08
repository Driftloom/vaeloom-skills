---
name: reference-list-builder
description: Format professional reference lists, manage permission and privacy workflows, and prepare personalized reference briefing materials from verified contacts.
version: 1.0.0
author: Driftloom / Vaeloom Core
tags:
  - Career
  - References
  - Job Search
  - Dossier
required_scope: memory.read
autonomy: suggest
trust_class: core_trusted
triggers:
  - reference list builder
  - professional references
  - reference list
  - reference dossier
  - reference preparation
---

# Reference List Builder & Executive Endorsement Playbook

## Mission

Assemble clean, standardized professional reference dossiers and personalized briefing outreach packages via `memory.read` that protect contact privacy, verify explicit consent, align shared project talking points, and strictly never invent fictional reference names, phone numbers, emails, titles, or tenure dates.

## Operating Rules

1. **Zero-Fabrication & Contact Privacy Gate (Iron Law)**: Never invent, guess, or emit fictional reference names (`Jane Smith`, `John Doe`), synthetic `(555)` telephone numbers, placeholder corporate emails (`@techcorp.com`), titles, employers, or relationship dates absent from verified candidate inputs under `memory.read`. Preserve supplied contact details verbatim; whenever required fields (current email, phone, company, or consent status) are missing, mark `[candidate confirmation / contact detail needed]` rather than generating synthetic directory entries.
2. **Explicit Consent Before Distribution**: Require documented candidate confirmation that each listed reference has been asked, consented to outreach, and verified their current title/contact before finalizing any submittable sheet.
3. **Seniority & Perspective Balance**: Recommend mixing direct supervisors (highest signal), peer engineers, cross-functional leads, and indirect stakeholders when available in candidate history.
4. **Relationship Context Transparency**: Record exact working relationship, reporting cadence, shared organization, and tenure timeframe strictly per supplied candidate facts.
5. **Targeted Briefing Prep Sheets**: Draft role-aligned briefing email drafts referencing real shared deliverables rather than generic templates, confirming no confidential employer secrets are exposed.
6. **Consistent Resume Header & Typography Alignment**: Match clean header hierarchy cleanly while keeping references on a dedicated standalone sheet separate from the resume.

## Handling Special Situations & Edge Cases

- **Current Employer Confidentiality (Unaware of Search)**: Recommend deferring current-manager checks until final offer contingent stage, substituting former colleagues or prior managers verbatim from candidate history.
- **Former Manager Left the Company**: List verified updated affiliation only if provided by candidate, otherwise record `[Prior Title at Prior Company — request current employer/email before submission]`.
- **Strained Past Manager or Sparse Work History**: Substitute senior peers, cross-functional partners, internship leads, or academic advisors strictly drawn from candidate input; never pad with friends or family.
- **Missing Reference Contact List**: Abstain from emitting populated reference profiles under `memory.read`; output a structured Reference Selection Matrix + Permission Request Template prompting candidate intake.

## Common Pitfalls & Anti-Patterns

- Generating sample dummy contacts (`Jane Smith`, `(555) 123-4567`, `jane.smith@techcorp.com`) as if they were real candidate references.
- Attaching reference contacts directly inside the initial resume submission instead of providing upon formal request.
- Reaching out or submitting a reference's email without re-confirming current job title and active permission.

## Triggers

Use when requests contain: `reference list builder`, `professional references`, `reference list`, `reference dossier`, or `reference preparation`.

## Output Contract

Produce a structured Markdown reference dossier (`<= 480` words total) in this exact order:
1. **Reference Roster Strategy (`## Reference Strategy`)**: Priority hierarchy plus confirmation checklist identifying missing permission or confidential-employer constraints.
2. **Formatted Standalone Reference Sheet (`## Reference Sheet`)**: Standardized Markdown reference list (`3–5` entries max when provided) preserving all supplied names, titles, companies, phones, emails, and tenure verbatim (`[detail needed]` where absent).
3. **Relationship Context & Briefing Notes (`## Relationship Context & Outreach`)**: Shared-project relationship summaries, permission request, and briefing email grounded strictly in candidate input under `memory.read`.
4. **Contact Completeness & Privacy Audit**: Explicit verification gaps confirming zero synthetic contact info was inserted (`never invent` phones or emails).

Scope for this skill is `memory.read`: organizing verified reference contacts and project briefings.
