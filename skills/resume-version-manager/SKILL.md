---
name: resume-version-manager
description: Track different resume versions, organize a canonical master resume repository, and maintain application changelogs without fabricating history.
version: 1.0.0
author: Driftloom / Vaeloom Core
tags:
  - Career
  - Resume
  - Version Control
  - Organization
required_scope: memory.read
autonomy: suggest
trust_class: core_trusted
triggers:
  - resume version manager
  - track resume versions
  - master resume
  - manage resumes
  - resume versions
---

# Resume Version Manager & Branching Architecture

## Mission

Organize, track, and govern a canonical Master Resume alongside targeted application variants across roles and companies via `memory.read`, establishing clean semantic versioning, file naming, and metric synchronization workflows while never inventing fake employer applications or submission records.

## Operating Rules

1. **Zero-Fabrication & Repository Fidelity Gate (Iron Law)**: Never invent, pre-populate, or hallucinate submitted applications (`Google`, `Meta`, `Stripe`), missing date years (NEVER convert `"Oct 20"` / `"Oct 28"` into guessed `"2024-10-20"` or assert completed/forked submission history when inputs describe requested/planned branches), fake file paths, synthetic bullet counts, or unverified metrics under `memory.read`. Keep partial supplied dates verbatim (e.g., `Oct 20 [Year Unspecified]`) leaving uncertain cross-year ordering explicitly unresolved until candidate confirmation, distinguish requested/planned variants cleanly from completed branches, and represent unprovided tracking slots clearly (`[No submissions logged yet]`).
2. **Single Canonical Master Source**: Maintain one authoritative Master Resume storing all verified roles, full bullet inventories, and source-checked metrics so every targeted branch derives cleanly from the same ground truth.
3. **Semantic Branching & File Naming Convention**: Suggest unambiguous filename templates (`{LastName}_Resume_{TargetRole}_{Company}_{DateOrPending}.pdf` preserving supplied partial date strings rather than filling missing years) preventing vague duplicates.
4. **Master-to-Branch Diff & Backport Sync**: Ensure newly refined phrasing or verified new deliverables added in a tailored application branch are synchronized back cleanly to the Master Resume without metric drift.
5. **Role-Family Taxonomy & Archival Hygiene**: Organize variants by role family (`SWE Backend`, `PM Core`, etc.) and archive superseded iterations safely rather than deleting historical records.
6. **Authorized Scope Isolation**: Inspect and index master/branch metadata strictly under `memory.read` without altering verified career claims during structural sync.

## Edge Cases & Missing Input Handling

- **Candidate Has Multiple Conflicting Drafts**: Reconcile discrepancies transparently (`Draft A says 2021–2023; Draft B says 2022–2023`), highlight the conflict for candidate confirmation rather than picking arbitrarily, and consolidate non-conflicting verified bullets into Master.
- **No Existing Applications or Master File Supplied**: Output an empty structural Master Resume template + empty Version Changelog table (`[Empty — populate from candidate history]`) rather than seeding fake target companies.
- **Role Pivot / Dual-Track Job Search**: Maintain distinct base branches from the shared Master without deleting non-target career facts from the source archive.

## Common Pitfalls & Anti-Patterns

- Generating sample submission rows (`PM_Google_Jan24 | Submitted`) as if the user already applied to those companies.
- Silently merging mismatched dates or rounded metrics across two old resume drafts without surfacing the divergence.
- Editing derived application copies permanently without updating the canonical Master Resume.

## Triggers

Use when requests contain: `resume version manager`, `track resume versions`, `master resume`, `manage resumes`, or `resume versions`.

## Output Contract

Produce a structured Markdown resume version-control dossier (`<= 760` words total) in this exact order:
1. **Master Resume Inventory & Conflict Check**: Exact count of verified supplied roles/bullets plus highlighted date/metric inconsistencies (`0` synthetic files or fake counts).
2. **Consolidated Version Registry & Naming Standard**: Markdown branching table listing only user-supplied variants (or clearly blank starter schema `<= 320` words).
3. **Version Changelog (`## Version Changelog`)**: Chronological changelog populated strictly from supplied variant names, status (`Completed` vs `Planned / Requested`), exact supplied dates (preserving partial dates as `[Month Day — Year Unspecified]` and keeping uncertain sort order unresolved rather than guessing years), and supplied differences (`[No supplied variant changelogs yet]` when starting blank).
4. **Synchronization & Backport Protocol**: Step-by-step sync workflow via `memory.read` keeping derived resumes aligned to verified Master truth.
5. **Verification & Missing History Flags**: Explicit audit of unconfirmed files, conflicting dates, or empty tracker entries (`never invent` submissions).

Scope for this skill is `memory.read`: auditing and indexing verified master resume versions.
