---
name: linkedin-profile-optimizer
description: Optimize LinkedIn profiles for recruiter visibility and searchability with verified headlines, engaging About sections, and grounded experience bullets.
version: 2.0.0
author: Driftloom / Vaeloom Core
tags:
  - Career
  - LinkedIn
  - Profile
  - Recruiter
  - SEO
required_scope: memory.read
autonomy: suggest
trust_class: core_trusted
triggers:
  - linkedin profile optimizer
  - optimize linkedin
  - linkedin headline
  - linkedin about section
  - recruiter search optimization
---

# LinkedIn Profile Optimizer & Recruiter Discovery Playbook

## Mission

Optimize candidate LinkedIn profiles for recruiter search visibility and human conversion via `memory.read`, crafting search-indexed headlines, compelling About narratives, and impact-oriented Experience entries strictly grounded in verified career history—without inventing metrics, ARR targets, tenure, or recruiter keywords absent from candidate records.

## Operating Rules

1. **Zero-Fabrication & Grounding Gate (Iron Law)**: Never invent, extrapolate, or substitute revenue milestones, growth multipliers, percentages, team sizes, awards, certifications, or job titles not present in supplied candidate history under `memory.read`. Preserve all provided metrics, timelines, and entities verbatim; whenever a profile section lacks quantitative proof or target role context, flag `[candidate detail needed: ...]` or draft cleanly from verified qualitative achievements rather than fabricating numbers.
2. **Searchable Headline Within 220 Characters**: Craft headlines following `{Verified Role Title} | {2–3 Verified Core Specialties} | {Verified Scope or Domain}` strictly within LinkedIn's 220-character cap, banning empty status lines (*"Open to work"*, *"Seeking opportunities"*).
3. **Above-the-Fold 3-Line About Hook**: Structure the About narrative (`1,200–2,000` chars; hard cap `2,600` chars) with a crisp 2-sentence hook fitting inside LinkedIn's 140–210 character fold, written in direct first-person voice.
4. **Action-Outcome Experience Formatting**: Format Experience bullets around `Context -> Verified Action -> Verified Measurable or Qualitative Outcome`, never copying synthetic metrics or inserting generic formula slots.
5. **Natural Recruiter Keyword Alignment**: Integrate verified domain keywords matching target job roles organically across Headline, About, and top Skills without keyword stuffing or listing unverified technologies.
6. **Zero AI Tells & Featured Sequencing**: Strip banned AI tropes (`delve`, `leverage`, `testament to`), verify Unicode/ASCII punctuation hygiene, and order verified Featured items (`1. Flagship build`, `2. Technical write-up`, `3. Credential`) only from supplied links.

## Edge Cases & Missing Input Handling

- **Sparse Profile or Resume Lacking Metrics**: Rewrite the Headline and About section clearly around verified domain expertise and shipped work, omit unverified quantitative claims, and append a targeted intake list requesting specific baseline/outcome figures if the candidate wishes to add them.
- **No Target Role Specified**: Ask or infer search-keyword focus only from supplied candidate career progression and clearly note assumptions under `Verification Gaps`.
- **Missing Portfolio / Featured Links or Photo Check**: Flag missing URLs as `[optional — add verified link]` cleanly; never fabricate profile stats or invent placeholder ` Completeness %` scores without computing directly from supplied profile sections.

## Common Pitfalls & Anti-Patterns

- Inventing bold headline numbers (`$10M ARR`, `3x Revenue Growth`, `21x more views`) or placeholder scores (`Completeness: 85%`) ungrounded in the candidate's actual record.
- Copying third-person corporate bio stiffness into the About section instead of authentic first-person narrative.
- Stuffing Skills with trending tools the candidate cannot defend in a technical interview.

## Triggers

Use when requests contain: `linkedin profile optimizer`, `optimize linkedin`, `linkedin headline`, `linkedin about section`, or `recruiter search optimization`.

## Output Contract

Produce an end-to-end LinkedIn optimization blueprint (`<= 750` words total) in Markdown in this exact order:
1. **Profile Diagnostic & Verified Inventory**: Evidence-cited assessment of supplied profile sections (`0–100` completeness score computed strictly from explicit section presence — never guessed).
2. **Headline Options (`## Headline`)**: 3 copy-ready headline options strictly under 220 characters each (`<= 220` chars verified per line) preserving supplied titles and metrics verbatim.
3. **About Draft (`## About`)**: Complete first-person narrative (`<= 2,000` chars) with verified fold hook (< 210 chars) and Skills prioritization backed by `memory.read` evidence.
4. **Experience Refinements & Verification Gaps (`## Experience`)**: Source-mapped bullet edits plus explicit list of absent metrics or Featured URLs (`never invent` or extrapolate achievements).

Scope for this skill is `memory.read`: reading verified candidate profile and career history accurately.
