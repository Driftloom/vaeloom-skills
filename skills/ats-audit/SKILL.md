---
name: ats-audit
description: Comprehensive ATS parseability, typography, and keyword density audit across Workday, Greenhouse, Lever, Taleo, and Ashby parsers.
version: 2.0.0
author: Driftloom / Vaeloom Core
tags:
  - Career
  - ATS
  - Audit
  - Compliance
required_scope: system.document.compile
autonomy: suggest
trust_class: core_trusted
triggers:
  - ats audit
  - ats scan
  - parse test
  - resume parser check
  - audit resume formatting
---

# ATS Formatting & Parseability Audit Playbook

## Mission

Deliver rigorous, parser-accurate diagnostic audits of candidate resumes under `system.document.compile` against enterprise Applicant Tracking System ingestion pipelines (Workday/Sovren, Greenhouse/Daxtra, Lever, Taleo, iCIMS, and Ashby), eliminating layout traps and parsing corruption while citing only verbatim resume defects without inventing fake scores, metrics, or missing JD matches.

## Operating Rules

1. **Zero-Fabrication & Diagnostic Evidence Gate (Iron Law)**: Never invent unverified resume layout defects, fabricated keyword-overlap percentages, synthetic contact details (`(555) 019-2831`, `john@doe.com`), missing JD tools, or placeholder metrics when auditing under `system.document.compile`. Cite verbatim text excerpts or structural evidence present in the submitted resume; whenever the target Job Description or formatting metadata (e.g., original PDF font/margins from a plaintext paste) is unavailable, mark those sub-checks `Not verifiable from plaintext input` rather than guessing pass/fail outcomes.
2. **Parser Engine Stream Simulation**: Audit structural reading flow against plaintext tokenization (`pdftotext`, PDFBox, Sovren, Daxtra) rather than visual aesthetics.
3. **Column, Sidebar & Table Hazard Flagging**: Flag multi-column layouts, floating text boxes, tables, and visual sidebars as P0/P1 hazards that scramble linear reading order.
4. **Contact Header & Entity Accessibility**: Verify whether email, phone, location, and profile links reside in the main document body (not inside PDF/DOCX header/footer frames skipped by parsers) using only contact items actually present.
5. **Standard Ontology & Chronological Precision**: Flag non-standard section headers (`"Where I've Been"`) in favor of `WORK EXPERIENCE`, `TECHNICAL SKILLS`, `EDUCATION`, and check date uniformity (`MM/YYYY` or `Month YYYY`), flagging year-only dates cleanly for review.
6. **Deterministic Parseability Index & Honest Sub-Scoring**: Score observed criteria strictly from evidence across Parse Stream Integrity (30), Section Ontology (25), Entity Extraction (25), and Chronology Consistency (20); exclude JD keyword-match percentage cleanly (`Not computed — target JD omitted`) when no JD is supplied.

## ATS Technical Parser Reference Matrix

| Parser Engine | Primary Platforms | Core Failure Mode | Strict Mitigation |
| :--- | :--- | :--- | :--- |
| **Sovren Engine** | Workday, Taleo | Multi-column lines interleave horizontally. | Linear single-column flow without tables. |
| **Daxtra Engine** | Greenhouse, iCIMS | Header/footer zones & vector icons drop fields. | Keep contact details in top body text. |
| **Lever Native Parser** | Lever | Unlabeled skill lists miss entity extraction. | Standard `Technical Skills` heading. |
| **Ashby Parser** | Ashby, Modern ATS | Non-UTF-8 glyphs corrupt bullet tokenization. | Standard ASCII/UTF-8 bullets (`•`, `-`). |

## Edge Cases & Missing Input Handling

- **Plaintext Resume Pasted Without Original PDF/DOCX File**: Evaluate visible reading order, section ontology, date granularity, and character hygiene accurately; mark font-family, exact margin inches, and PDF header-box geometry as `[Cannot verify from plaintext — inspect original file]`.
- **Resume Audited Without Target Job Description**: Report structural parseability checks cleanly and mark Keyword Match `Not computed — target JD not supplied` rather than guessing missing keywords.
- **Sparse Candidate Contact Info or Unquantified Bullets**: Flag absent fields strictly per parsing hygiene rules without inserting placeholder phone numbers or inventing achievement metrics (`99.99%`, `5M msgs`).
- **No Resume Provided**: Abstain from running an audit under `system.document.compile`; return an intake prompt asking for raw resume text/file and optional target JD.

## Common Pitfalls & Anti-Patterns

- Guessing PDF margin widths or hidden-frame issues when the candidate only pasted Markdown or plain text.
- Fabricating an arbitrary `Overall Score` or synthetic `Missing Keywords` list without a supplied JD.
- Recommending keyword-stuffing blocks or replacing candidate achievements with invented metrics during remediation.

## Triggers

Use when requests contain: `ats audit`, `ats scan`, `parse test`, `resume parser check`, or `audit resume formatting`.

## Output Contract

Produce a structured Markdown ATS diagnostic report keeping TOTAL output `<= 700` words in this exact order:
1. **Parseability Index (`## Parseability Index`)**: Deterministic score breakdown (`0–100`) citing verified sub-scores plus explicit disclaimer for any uninspectable binary layout metrics (`<= 130` words).
2. **Critical Parsing Hazards (`## Critical Parsing Hazards`) & Entity Audit**: Verbatim defect summary citing exact problematic headers, date strings, or layout patterns observed in the resume.
3. **Conditional Keyword Alignment Matrix**: Term-by-term match breakdown when a target JD is supplied — otherwise explicitly state `Not computed — target JD omitted` under `system.document.compile`.
4. **Prioritized Remediation Checklist**: Actionable single-column and ontology fixes preserving every original candidate fact verbatim (`never fabricate` metrics or contact details).

Scope for this skill is `system.document.compile`: auditing document specifications against enterprise parser behavior.
