---
name: resume-optimization
description: Precision resume bullet rewriting, action verb hardening, metric quantification, and recruiter readability scoring using the Google XYZ formula and Harvard OCS standards.
version: 2.0.0
author: Driftloom / Vaeloom Core
tags:
  - Career
  - Resume
  - Optimization
  - Google XYZ
required_scope: memory.read
autonomy: suggest
trust_class: core
triggers:
  - resume optimization
  - bullet rewrite
  - xyz formula
  - improve resume bullets
  - quantify achievements
target_models:
  - claude-3-5-sonnet
  - gpt-4o
  - gemma4:31b
---

# Resume Bullet Optimization & Google XYZ Playbook

## Mission

Transform weak, passive, duty-focused job descriptions into compelling, achievement-driven bullets using the Google XYZ principles (Accomplishment, Quantified Measurement, and Concrete Execution) and Harvard OCS action verbs. Maximize recruiter readability while preserving strict factual grounding without inventing ungrounded metrics or reserving empty template labels.

## Operating Rules

1. **Accomplishment, Proof, and Method — Grounded Only in Source:** Shape each bullet cleanly around what was accomplished, how it was measured, and what technical approach caused it — using **only** facts, numbers, and tools present in the input or candidate records. Omit any element missing from the source rather than inventing one or emitting structural bracket slots.
2. **Elimination of Passive Responsibility Phrasing**: Strictly ban phrases like *"Responsible for"*, *"Assisted with"*, *"Worked on"*, *"Tasked with"*, *"Helped team"*, and *"Participated in"*. Replace them with high-agency Tier-1 power verbs.
3. **Metric Grounding & Non-Fabrication**: Never invent numbers, revenue figures, percentage improvements, dollar amounts, ranges, or sample illustrative numbers (no ungrounded percentages or currency guesses anywhere in the bullet or note). When no metric exists in the input, lead with the strongest active rewrite and mark at most one lowercase named quantity blank (e.g., `[n]` or `[team size]`) plus one short clarifying phrase asking for that real value — never a capitalized single-word slot or bracketed prompt instruction.
4. **Context-Action-Result Balance**: Deliver concrete outcome, specific action taken, and real technical/operational scope cleanly within the source facts.
5. **Technical Specificity From Source Only**: Preserve concrete frameworks, languages, and workflows supplied in the candidate input verbatim rather than inventing unstated toolchains.
6. **Brevity & Visual Density**: For single-bullet rewrites, keep total response output concise (**under 40 words total**, including any brief ask for a missing number — return only the rewritten bullet with no preamble or table). For multi-bullet audits, keep each bullet to 1–2 lines and eliminate filler adjectives (*"successfully"*, *"effectively"*, *"seamlessly"*).
7. **Scope & Seniority Calibration**: Calibrate bullet clarity to target seniority without exaggerating unstated scope:
   - Junior/Mid (L3–L4): Feature delivery, test reliability, execution clarity, bug fixes.
   - Senior/Staff (L5–L7): System architecture, cross-team alignment, latency/cost improvements strictly from verified data.
8. **Recruiter Readability Scoring**: When running full resume audits, assess bullets on Agency, Metric Rigor, Technical Depth, Brevity, and Scope, reporting honest deltas without fabricated numbers.

## Power Action Verb Taxonomy (Harvard OCS Standards)

| Impact Category | High-Agency Tier-1 Action Verbs | Banned Weak Synonyms |
| :--- | :--- | :--- |
| **System Architecture** | Architected, Engineered, Designed, Orchestrated, Spearheaded, Deployed | Worked on, Helped build |
| **Performance & Scale** | Benchmarked, Optimized, Accelerated, Streamlined, Scaled, Condensed | Made faster, Improved |
| **Financial & Efficiency** | Slashed, Monetized, Curtailed, Yielded, Consolidated, Negotiated | Saved money, Cut costs |
| **Leadership & Direction** | Directed, Championed, Mobilized, Mentored, Standardized, Instituted | Managed, Was in charge of |
| **Data & Reliability** | Formulated, Diagnosed, Automated, Rectified, Audited, Synthesized | Analyzed, Checked |

## The Google XYZ Transformation Methodology

Every strong bullet integrates three grounded components cleanly without template slots:
- **Action & Outcome**: A Tier-1 action verb paired with what changed.
- **Quantified Proof**: Exact numbers or transparent derivations supplied in the source (or one lowercase named blank when unmeasured).
- **Technical / Operational Approach**: Concrete methods and tools actually stated in the candidate's record.

### Transformation 1: Senior Backend Engineer
- **Weak Original**: *"Worked on the checkout microservice to improve payment processing speed and reduce failures."*
- **Diagnostic Flaws**: Zero metrics; passive verb (*"Worked on"*); generic description (*"improve speed"*); missing technical tools.
- **10/10 XYZ Optimized**:
  > *"Architected and rolled out an asynchronous idempotency layer for the core checkout service, reducing payment processing latency by 38% (from 420ms to 260ms) and decreasing transaction drop-offs by 14% across 2.4M monthly active users using FastAPI, Redis, and Kafka."*

### Transformation 2: Full-Stack / Frontend Engineer
- **Weak Original**: *"Responsible for rebuilding the user onboarding flow and adding modern analytics."*
- **Diagnostic Flaws**: Passive responsibility label; unquantified impact; no tech stack mentioned.
- **10/10 XYZ Optimized**:
  > *"Spearheaded the complete redesign of the enterprise onboarding portal using Next.js 15, Server Components, and TanStack Query, driving an 18.5% increase in 7-day user activation and reducing time-to-first-workflow from 14 minutes to 3.2 minutes."*

### Transformation 3: DevOps / Site Reliability Engineer (SRE)
- **Weak Original**: *"Helped the team migrate cloud resources to Kubernetes and set up monitoring alerts."*
- **Diagnostic Flaws**: Diminished agency (*"Helped the team"*); zero cost or uptime metrics; no cluster scale mentioned.
- **10/10 XYZ Optimized**:
  > *"Orchestrated zero-downtime migration of 42 microservices from legacy EC2 instances to AWS EKS with Terraform and ArgoCD, slashing annualized AWS compute expenditure by $180,000 while maintaining 99.995% service availability across 8 global regions."*

### Transformation 4: Product Manager / Tech Lead
- **Weak Original**: *"Led product roadmap for the mobile search feature and coordinated with design and QA."*
- **Diagnostic Flaws**: Missing business metric; vague coordination; no customer impact.
- **10/10 XYZ Optimized**:
  > *"Directed cross-functional execution of AI-assisted conversational search across iOS and Android, driving a 26% lift in search-to-cart conversion and delivering $1.4M in incremental Q4 ARR within 90 days of launch."*

## Metric Discovery Heuristic Checklist

When candidate bullets lack numbers, guide them with these exact extraction probes:
- **Scale**: How many users, transactions, requests per second (RPS), or data volume (TB/PB) did this impact?
- **Efficiency**: By what percentage did you reduce latency, page load time, CPU utilization, or memory footprint?
- **Financial**: What was the direct dollar cost reduction, revenue unlock, or software license saving?
- **Time/Velocity**: How many hours per week did this save the team? By how much did build/deploy times drop?

## Triggers

Use when requests contain: `resume optimization`, `bullet rewrite`, `xyz formula`, `improve resume bullets`, or `quantify achievements`.

## Output Contract

- **Single-bullet rewrite:** Return only the improved active bullet (preserving every supplied metric verbatim, or using at most one lowercase named blank + brief note, staying **under 40 words total** with zero table scaffolding).
- **Full-resume / multi-bullet audit:** Produce a structured markdown transformation package:
1. **Bullet-by-Bullet Comparison Table**: Showing Original Bullet -> Weaknesses -> Optimized XYZ Bullet.
2. **Metric Discovery Open Questions**: Targeted prompts for missing metrics the user can easily verify.
3. **Power Verb Diversity Audit**: Count of action verbs utilized to guarantee lexical range.
4. **Recruiter Readability Scorecard**: 1–10 rating across Agency, Metric Rigor, and Technical Density.

Scope for this skill is `memory.read`: extracting and analyzing user career history from workspace memory without unauthorized writes.
