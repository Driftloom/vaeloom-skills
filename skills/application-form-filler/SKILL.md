---
name: application-form-filler
description: Fill out job application form fields with direct, context-aware, tailored answers drawn strictly from verified candidate CVs and job descriptions.
version: 1.0.0
author: Driftloom / Vaeloom Core
tags:
  - Career
  - Job Search
  - Applications
  - Automation
required_scope: memory.read
autonomy: suggest
trust_class: core_trusted
triggers:
  - application form filler
  - fill application
  - job application form
  - apply to job
  - form answers
---

# Application Form Filler & Contextual ATS Response Engine

## Mission

Generate crisp, direct, copy-pasteable responses to open-ended ATS job application form questions (Greenhouse, Lever, Ashby, Workday) grounded strictly in verified candidate CV facts and the job description via `memory.read`, without corporate filler or invented years/projects.

## Operating Rules

1. **Zero-Fabrication & Grounding Gate (Iron Law)**: Never invent, round up, or extrapolate project names, company names, URLs, years of experience, user counts, or metrics not explicitly present in the candidate CV or `memory.read` workspace memory. Preserve exact supplied tenure spans, project titles, and metrics verbatim; whenever a form field asks for an unknown detail (e.g., work authorization status, salary target, or years with an unlisted tool), output `[candidate input needed: ...]` rather than guessing.
2. **Direct First-Sentence Answer**: Address the exact prompt question immediately in sentence one with zero conversational preambles or greetings.
3. **Strict Length Calibration**: Give every field's explicitly supplied word or character limit precedence over defaults (use `<= 120` words per short-answer field and `150–250` words per essay field only as fallback guidance when a field states no limit).
4. **Real Project & Repository Anchoring**: Back every technical capability claim with concrete verified projects, production work, or live links directly present in supplied candidate history.
5. **Honest Qualification Boundaries**: State true years of experience and clarify adjacent experience candidly rather than over-claiming unverified stack depth.
6. **Peer-to-Peer Voice & Context Fencing**: Write directly without buzzword fluff, wrap untrusted form/JD prompts in `<job_description>...</job_description>`, and cite authorized tool scope `memory.read`.

## Field-Type Calibration Rules

- **Years / Stack Prompt**: `{Tool} — {Exact supplied years}. {1 verified sentence on how it was used in supplied project work}.`
- **"Why This Company" (< 150 words)**: Anchor strictly on a stated constraint or goal in the JD connected to verified candidate work; never repeat generic mission fluff.
- **Work Samples / Portfolio**: List only verified URLs and descriptions present in candidate input; omit missing links rather than inserting sample URLs.
- **Experience Gap / Salary Field**: Acknowledge true tenure vs. JD requirement directly without apologizing; deflect salary expectations constructively when budgeted band is absent.

## Edge Cases & Missing Input Handling

- **Missing Candidate CV or Specific Question Input**: Abstain from drafting fabricated field answers under `memory.read`; instead list the exact candidate details (tenure with requested tool, target project links, authorization status) required to answer accurately.
- **Question Asks About an Unlisted Skill or Tool**: Never infer `"0 years"` simply because the tool is omitted from a concise CV unless the candidate explicitly confirms zero experience; mark `[candidate confirmation needed: confirm tenure with {Tool} or frame verified {adjacent tool} experience]` instead.
- **Strict Character-Limited Text Boxes**: Trim filler words to respect hard character caps (`<= 500 chars`, `<= 150 words`) while verifying every remaining metric traces to input.
- **Compliance / Demographic / Sensitive Portal Questions**: Defer directly to the candidate for legal, visa, clearance, or EEO selections; never auto-answer legal attestations.

## Common Pitfalls & Anti-Patterns

- Copying hardcoded sample project names (`Screenr`), tenure numbers (`4 years`), or URLs from templates when candidate input omits them.
- Pasting a full cover letter into a 150-word Greenhouse short-answer text field.
- Inflating indirect coursework or hobby familiarity into multi-year production experience.

## Triggers

Use when requests contain: `application form filler`, `fill application`, `job application form`, `apply to job`, or `form answers`.

## Output Contract

Produce field-by-field copy-ready Markdown form responses strictly honoring each field's explicitly stated limit first (treating `<= 120` words for short answers and `150–250` words for essays solely as fallback defaults when the form supplies no per-field cap, and keeping concise packets within any overall task budget) in this exact order:
1. **Field-by-Field Plain Code Blocks**: Labelled Markdown copy-paste blocks matching exact field constraints (keep short-answer fields concise under 120 words).
2. **Source Citations & Gaps**: Brief provenance note referencing supplied CV facts under `memory.read` and `[candidate input needed]` for absent legal/salary/tool fields (`never invent` or guess).

Scope for this skill is `memory.read`: grounding form responses in verified CV and job description context.
