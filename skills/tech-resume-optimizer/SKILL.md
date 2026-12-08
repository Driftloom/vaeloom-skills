---
name: tech-resume-optimizer
description: Optimize resumes for software engineering, PM, DevOps, and technical roles while preserving verified architecture scope, tech stacks, and metrics.
version: 1.0.0
author: Driftloom / Vaeloom Core
tags:
  - Career
  - Resume
  - Engineering
  - Technical
  - DevOps
required_scope: memory.read
autonomy: suggest
trust_class: core_trusted
triggers:
  - tech resume optimizer
  - software engineer resume
  - tech resume
  - swe resume
  - developer resume
---

# Tech Resume Optimizer & Software Engineering Architecture

## Mission

Optimize software engineering, SRE, DevOps, ML, and technical PM resumes via `memory.read` for technical depth, clean stack taxonomy, architectural clarity, and ATS parsing accuracy—while preserving every supplied service scale, stack tool, date, GitHub handle, and reliability metric verbatim without fabricating numbers.

## Operating Rules

1. **Zero-Fabrication & Technical Truthfulness Gate (Iron Law)**: Never invent, extrapolate, or add technologies, tools, request throughput (RPS/RPM), latency numbers, dataset sizes, uptime SLAs, microservice counts, GitHub handles, or phone numbers absent from candidate history under `memory.read`. Every entry under `## Skills` MUST appear verbatim in the candidate's raw experience or stack list — never inject requested JD tools the candidate did not report using; place any missing JD skills strictly inside the final Missing Gap checklist.
2. **Clean Technical Stack Taxonomy**: Group ONLY verified candidate-reported technologies into scannable categories (`Languages`, `Frameworks & Runtimes`, `Cloud & Infrastructure`, `Data & Storage`), excluding unverified tools and subjective numeric skill ratings.
3. **Architectural Ownership & Clean Output Framing**: Rewrite passive bullets strictly from supplied facts using `{Power Verb} + {Technical System} + {Mechanism/Stack} + {Verified Impact or Operational Context}` directly inside `## Experience`, without quoting raw original passive phrasing (`never repeat passive originals`) or embedding inline meta-commentary notes between resume bullets.
4. **Production Reliability & Defense Readiness**: Feature only technical choices, reliability wins, and repos the candidate actually built and can defend deeply in live architecture interviews.
5. **ATS + Engineer Dual Readability**: Maintain clean single-column publication formatting alongside scannable project/GitHub headers (omitting missing handles cleanly without creating placeholders).
6. **Gap & Adjacent-Stack Transparency**: Keep unverified target stack requirements strictly in the bottom Gap checklist rather than adding them into `## Skills` or `## Experience`.

## Edge Cases & Missing Input Handling

- **Bullets Missing Performance Scale or Quantitative Outcomes**: Improve architectural specificity from verified stack details without fabricating latency or SLA percentages, appending missing quantitative questions strictly in the bottom checklist.
- **Missing GitHub, Portfolio, or Contact Details**: Omit absent contact/URL lines cleanly; never emit placeholder handles, email addresses, or phone numbers.
- **Sparse Experience or Junior Developer Input**: Highlight authentic shipped software projects, tests, and repo architecture concisely within 1 page (`<= 450` words) without padding or repeating raw bullet wording.
- **No Candidate Resume Supplied**: Abstain from rewriting; request the candidate's current resume/project notes and target technical role first.

## Common Pitfalls & Anti-Patterns

- Copying target JD technologies that the candidate has not reported using into `## Skills` or bullets (every listed tool MUST originate in candidate history).
- Embedding before/after quotes (`raw passive wording`) or inline provenance commentary inside the `## Experience` resume draft itself.
- Using visual skill progress bars or multi-column sidebars that corrupt Workday/Greenhouse ingestion.

## Triggers

Use when requests contain: `tech resume optimizer`, `software engineer resume`, `tech resume`, `swe resume`, or `developer resume`.

## Output Contract

Produce a clean single-column Markdown technical resume (targeting `<= 780` words for concise profiles while allowing longer supplied projects/histories to expand cleanly or asking candidate approval before shortening supplied project text) in this exact order:
1. **Header & Summary (`when supplied in input`)**: Preserve supplied contact header/links verbatim (if omitted, omit header completely rather than emitting `{City, State}`/`{Email}` template braces) and write a crisp role-aligned summary using strictly candidate-verified tools (`NEVER inject requested JD frameworks/languages into the Summary unless the candidate input reported using them`).
2. **Categorized Technical Skills (`## Skills`)**: Scannable categories containing ONLY verified candidate-reported tools (zero added JD buzzwords; `<= 100` words).
3. **Optimized Experience Rewrites (`## Experience`)**: Clean publication-ready single-column bullets (`targeting <= 420` words on standard 1-page profiles; yield to full supplied experience) preserving candidate dates, tools, and metrics verbatim with zero inline meta-notes, zero `{Company Name}`/`{Dates}` invented slots when absent, and zero quoted raw passive originals.
4. **Projects, Certifications & Education (`## Projects`, `## Certifications`, `## Education` — ONLY emit each heading if candidate input supplied projects, certifications, or education)**: Preserve verified certifications (e.g., cloud/security certs), academic degrees, institutions, and project details verbatim; **omit absent sections cleanly** rather than outputting placeholder skeletons.
5. **Missing Scale & Stack Gaps (`## Verification Gaps`)**: Concise bottom summary (`<= 120` words) listing unquantified metrics (`[optional candidate metric needed: QPS / latency / scale]`) and verified-vs-missing stack boundaries without hallucinating percentages, tools, or throughput.

Scope for this skill is `memory.read`: optimizing verified engineering resumes accurately.
