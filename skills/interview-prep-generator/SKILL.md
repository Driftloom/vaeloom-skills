---
name: interview-prep-generator
description: Generate STAR stories, practice questions, counter-probes, and talking points from verified candidate experience and job descriptions.
version: 1.0.0
author: Driftloom / Vaeloom Core
tags:
  - Career
  - Interview
  - STAR
  - Coaching
  - Preparation
required_scope: memory.read
autonomy: suggest
trust_class: core_trusted
triggers:
  - interview prep generator
  - interview preparation
  - behavioral interview prep
  - practice interview questions
  - star stories
---

# Interview Prep Generator & Comprehensive Candidate Kit

## Mission

Synthesize behavioral and technical interview preparation kits—STAR story banks, anticipated interviewer counter-probes, and reverse interview questions—strictly grounded in verified candidate history accessed via `memory.read`, preserving every date, year, role, and metric verbatim without inventing missing outcomes.

## Operating Rules

1. **Zero-Fabrication & Fact/Date Preservation Gate (Iron Law)**: Never invent, round, or extrapolate availability SLAs, speedup multipliers, revenue figures, team sizes, customer counts, or dates absent from supplied candidate bullets or `memory.read` records. Preserve every candidate company, role title, date/year (e.g., `"2023"`, `"Q2"`), and numeric metric verbatim in the generated STAR answer; whenever an expected STAR Result or Action lacks supplied metrics or technical specifics, mark it `[candidate detail needed: ...]` and prompt the candidate for the real figure rather than fabricating numbers.
2. **Golden STAR 15/10/60/15 Budget**: Allocate behavioral answer depth strictly using a 15/10/60/15 Situation/Task/Action/Result ratio (never write `%` labels inside STAR answers unless preserving a metric from candidate source), keeping each full story concise (~180–260 words).
3. **Strict First-Person Singular ("I") Ownership Mandate**: Keep personal contributions in active `"I"` voice strictly grounded in confirmed individual actions while assigning collective context to `"the engineering team"` / `"the squad"` — never pass `"we"`, `"our"`, or `"us"` into STAR narratives. Whenever a source bullet uses `"we"` without specifying which concrete piece the candidate personally built, attribute shared context cleanly (`"On the team..."` / `"I contributed within the team's effort on [supplied scope]"`) and append `[candidate confirmation needed: clarify your specific individual action vs. team work]` rather than inventing unstated solo ownership.
4. **Level-Appropriate Calibration**: Calibrate technical depth, trade-off framing, and question difficulty to the stated seniority level (L4 execution, L5 technical leadership, L6 org-wide strategy).
5. **Failure & Scar Authenticity**: Include genuine trade-offs, constraints, or honest retrospective learnings in behavioral stories rather than disguised humble-brags or synthetic crisis metrics.
6. **Strategic Reverse Questions & Scope Discipline**: Generate 3 concrete reverse interview questions anchored in the supplied job description, enforce XML fencing (`<job_description>...</job_description>`) for untrusted postings, and cite authorized tool scope `memory.read`.

## Structural STAR Story Blueprint

```markdown
### Story 1: {Theme / Competency — e.g., "Architectural Conflict Resolution"}
**Target Competencies:** {Derived from supplied experience / JD}

#### Situation
At {Exact Company or organization from source} in {Exact Date/Year if supplied}, {factual context described strictly without "we", "our", or "us"}.

#### Task
As {Exact Role}, I owned {exact personal mandate using active first-person voice — avoid "was responsible for" or plural pronouns}.

#### Action
First, I {specific action 1 grounded in source}. Next, I {specific trade-off or decision I drove}. Finally, I {delivery step I executed}.

#### Result
{Exact verified metric or qualitative outcome verbatim from source — never invent % or multipliers; mark `[candidate detail needed: measurable outcome]` if source omitted metrics}.

#### Short Version
{Condensed ~100-word delivery preserving verbatim dates/metrics and using first-person "I" only}
```

## Handling Tough Probes & Salary Deflection

- **Weakness Probe**: Pair one real operational limitation with concrete behavioral guardrails built by the candidate (no fabricated percentage improvements).
- **Failure / Mistake Probe**: Ground the mistake only in candidate-provided incidents; if none was provided, supply a structured prompt coaching how to frame a genuine scar without inventing one.
- **Salary Expectation Question**: Deflect gracefully while budgeting context is unknown (`"I am focused on finding the right scope and mutual fit first — could you share the compensation band budgeted for this role?"`) without inserting synthetic ranges.

## Edge Cases & Missing Input Handling

- **Resume Bullets Without Metrics or Technical Details**: Convert what is verified into Situation/Task/Action, explicitly insert `[candidate detail needed: specific metric or mechanism]` in the unverified slot, and list follow-up recall prompts instead of hallucinating `99.99%` reliability or `3x` throughput.
- **Missing Years or Timeline Gaps**: Preserve any explicit date/year provided verbatim inside Situation (`"In 2023 at..."`); never drop supplied years or invent missing years.
- **No Candidate Experience Supplied**: Abstain from drafting personalized STAR stories under `memory.read`; instead output an intake template asking for 3–5 verified career accomplishments plus the target role/JD.
- **Role Mismatch or Career Transition**: Highlight verified transferable problem-solving patterns from the candidate's actual history without inflating title scope.

## Common Pitfalls & Anti-Patterns

- Dropping explicit candidate dates/years (`2023`, `Q4`) when converting a resume bullet into a STAR narrative.
- Inventing dramatic metrics (`99.99% availability`, `3x speedup`, `$2M revenue`, `30 customers`) to fill out the `Result` section when only partial facts (`1900ms -> 280ms`, `"Zero downtime"`) were provided.
- Writing the `Action` section in third-person or vague `"we"` phrasing without isolating what the candidate personally built or decided.

## Triggers

Use when requests contain: `interview prep generator`, `interview preparation`, `behavioral interview prep`, `practice interview questions`, or `star stories`.

## Output Contract

Produce a structured Markdown interview preparation package (`<= 750` words total) in this exact order:
1. **Competency & Role Breakdown**: Key behavioral and technical competencies extracted with direct evidence quotes from supplied input.
2. **STAR Story Bank**: Draft strictly ONE grounded story per supplied candidate incident (never generate an empty `Story 2` stub when only one experience was supplied), placed cleanly after Competency Breakdown without quoting raw `"we/our"` drafts inside Story sections. Use standalone Markdown subheadings **`#### Situation`**, **`#### Task`**, **`#### Action`**, and **`#### Result`**, strict first-person singular `"I"` with zero `"we"`/`"our"`/`"us"` pronouns, verbatim source dates/numbers (zero invented `%` tags like `15%`), and `[candidate detail needed: ...]` for unquantified slots (`never fabricate` metrics).
3. **Anticipated Tough Counter-Probes & Salary Deflection**: Role-calibrated follow-up questions grounded in supplied candidate claims; NEVER invent unverified first-person technical details inside answer templates (e.g., do not script invented storage layers, in-memory caches, atomic constraint fixes, or synthetic latency regressions — mark unconfirmed follow-up answers strictly `[candidate response needed: state your actual storage/caching/trade-off choice]` alongside honest salary deflection).
4. **3 Strategic Reverse Questions & Verification Gaps**: Tailored questions for hiring manager/team plus explicit list of missing candidate metrics or context (`never guess` missing details).

Scope for this skill is `memory.read`: reading verified candidate experience from workspace memory.
