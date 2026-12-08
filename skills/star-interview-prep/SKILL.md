---
name: star-interview-prep
description: Amazon Bar Raiser and Tier-1 engineering behavioral interview coaching, structured STAR storytelling, and executive presence simulation.
version: 2.0.0
author: Driftloom / Vaeloom Core
tags:
  - Career
  - Interview
  - STAR
  - Coaching
required_scope: memory.read
autonomy: suggest
trust_class: core_trusted
triggers:
  - star interview prep
  - star prep
  - mock interview
  - behavioral interview
  - bar raiser prep
---

# STAR Behavioral Interview & Bar Raiser Coaching Playbook

## Mission

Coach candidates for Tier-1 technical behavioral interviews (Amazon Bar Raiser, Google, Meta) via `memory.read` by structuring verified experiences into 15/10/60/15 Situation-Task-Action-Result narratives that prove personal `"I"` agency, honest engineering trade-offs, and follow-up probe resilience—without ever inventing outage SLAs, QPS figures, latency numbers, or organizational outcomes.

## Operating Rules

1. **Zero-Fabrication & Grounded Metric Gate (Iron Law)**: Never invent, extrapolate, or inflate latency reductions (`1,850ms -> 42ms`), concurrent user spikes (`18,000`), CPU drop figures (`28%`), order counts, downtime percentages, or adoption counts absent from candidate notes under `memory.read`. Preserve every supplied company, date/year, metric, and failure outcome verbatim; whenever a Result or technical detail needs proof the candidate omitted, insert `[candidate metric needed: before/after latency, throughput, or organizational adoption]` and coach how to retrieve it rather than fabricating dramatic flash-sale statistics.
2. **STAR 15/10/60/15 Budget**: Allocate story depth cleanly across a 15/10/60/15 Situation/Task/Action/Result ratio (never write `%` tags next to Situation/Task/Action/Result headers unless echoing a metric supplied by the candidate).
3. **Strict First-Person Singular ("I") Ownership Mandate**: Replace every `"we"`, `"our"`, or `"us"` pronoun inside `Situation`, `Task`, `Action`, and `Result` sections with neutral team nouns (`"the engineering team"`) plus concrete first-person singular actions (`I analyzed`, `I proposed`, `I refactored`), eliminating the `"We Trap"` completely and avoiding passive phrases (`responsible for`, `was tasked`).
4. **Bar Raiser Competency & Seniority Calibration**: Map stories cleanly to core competencies (`Ownership`, `Dive Deep`, `Disagree & Commit`, `Bias for Action`, `Customer Obsession`, `Deliver Results`) calibrated precisely to L4 (feature code), L5 (team architecture), or L6 (org-wide RFC strategy).
5. **Genuine Trade-Off & Failure Honesty**: Include at least one concrete engineering compromise (consistency vs latency, speed vs safety) and ensure failure stories recount authentic execution mistakes with durable remediation—not disguised humble-brags.
6. **Follow-Up Stress-Test Probe Simulation**: Prepare 3 pointed Bar Raiser follow-up probes testing technical depth, rollback fallbacks, and alternate paths anchored strictly in claims the candidate actually made.

## Competency Signal Reference Matrix

| Competency | Typical Probe Theme | Key Bar Raiser Signal |
| :--- | :--- | :--- |
| **Ownership** | Acting beyond ticket boundary | Long-term systemic fix without waiting. |
| **Dive Deep** | Root cause debugging | Protocol/metric forensics vs guessing. |
| **Disagree & Commit** | Pushback with lead or PM | Data-backed persuasion; aligned execution. |
| **Bias for Action** | Ambiguity under time pressure | Calculated blast-radius risk & rollback. |
| **Customer Obsession** | Advocating against shortcut | Measurable user friction removed. |
| **Deliver Results** | Rescuing slipped milestone | Ruthless de-scoping & blocker removal. |

## Edge Cases & Missing Input Handling

- **Raw Candidate Story Lacks Metrics or Scale Details**: Structure `Situation` and `Action` faithfully from qualitative facts, mark unquantified `Result` clauses `[candidate figure needed: ...]` cleanly, and prioritize durable operational impact (`adopted as team runbook`, `zero repeat manual intervention` if stated) over invented numbers.
- **Candidate Only Participated in a Group Effort ("We")**: Ask targeted probing questions separating personal pull requests, design docs, or triage commands from peer contributions before locking final `"I"` wording.
- **No Specific Target Story Supplied**: Provide an empty Bar Raiser Story Intake Grid prompting 1 ownership, 1 deep-dive bug, and 1 disagreement scenario rather than fabricating a story.

## Common Pitfalls & Anti-Patterns

- Fabricating impressive operational numbers (`100% -> 28% CPU`, `1,850ms -> 42ms`, `3.2M orders`, `12 backend services`) to turn a rough qualitative draft into a dramatic masterclass.
- Leaving passive `"we"` phrasing inside `Action` so the interviewer cannot isolate the candidate's actual ownership.
- Framing fake flaws (*"I care too much about code quality"*) during failure probes.

## Triggers

Use when requests contain: `star interview prep`, `star prep`, `mock interview`, `behavioral interview`, or `bar raiser prep`.

## Output Contract

Produce a structured Markdown behavioral coaching dossier in this exact order:
1. **Competency & Seniority Calibration**: Target Bar Raiser competency, L4/L5/L6 depth expectation, and explicit honesty check identifying missing scale facts (`<= 120` words).
2. **Four-Part STAR Narrative (`#### Situation`, `#### Task`, `#### Action`, `#### Result`)**: Spoken script (`200–320` words) under standalone Situation, Task, Action, and Result headings (draft strictly one story per provided incident; never duplicate stub stories or quote raw `"we/our"` drafts inside the story block), strict first-person singular `"I"` with zero `"we"`/`"our"`/`"us"` pronouns, verbatim source dates/metrics, and `[candidate metric needed]` where unquantified (never emit `%` ratio labels).
3. **"I" Agency Audit & Provenance Trace**: Explicit audit confirming every personal action claim maps to candidate input under `memory.read` (`0` overstated credit).
4. **3 Follow-Up Stress-Test Probes & Readiness Assessment**: Bar Raiser counter-questions plus deterministic readiness scoring (`1–10` across Depth, Ownership, Grounded Impact) flagging missing evidence openly (`never fabricate` metrics).

Scope for this skill is `memory.read`: auditing and structuring candidate experiences accurately.
