---
name: job-discovery-radar
description: Autonomous job discovery, verified career portal monitoring, company hiring intelligence extraction, and live posting validation with SSRF protection.
version: 2.0.0
author: Driftloom / Vaeloom Core
tags:
  - Career
  - Job Search
  - Radar
  - Automation
required_scope: system.browser.read
autonomy: autonomous
trust_class: core_trusted
triggers:
  - job discovery radar
  - job search
  - find jobs
  - career radar
  - scrape job posting
---

# Autonomous Job Discovery Radar & Hiring Intelligence Playbook

## Mission

Discover, validate, and structure high-signal engineering job openings from direct ATS career portals (Greenhouse, Lever, Ashby, Workday) under `system.browser.read`, defending against stale ghost listings, SSRF hazards, and staffing middlemen while reporting strictly observed posting attributes without inventing compensation bands, funding details, or match percentages.

## Operating Rules

1. **Zero-Fabrication & Live Observation Gate (Iron Law)**: Never invent live job URLs, open job titles, salary ranges, equity grants, posting freshness days, HTTP status checks, funding rounds, or match percentages unless directly observed from verified fetched responses under `system.browser.read` or explicitly provided in user context. Whenever live web/browser access is unavailable or a posting omits fields such as salary or company stage, mark them `Not verified / Unavailable in current environment` and list prioritized concrete verification steps rather than synthesizing plausible job queue tables.
2. **SSRF Guard, DNS Resolution & URL Formatting Hygiene**: Validate every target URL strictly before fetching: enforce HTTPS, resolve each hostname via DNS prior to connecting so hostnames resolving to private (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`), loopback (`127.0.0.0/8`, `::1`), link-local (`169.254.0.0/16`, `fe80::/10`), ULA (`fc00::/7`), or reserved IPs are rejected before opening sockets, and re-validate any off-domain redirect target by the same DNS/IP gate. When logging blocked SSRF targets or reporting verified URLs, NEVER wrap any URL inside Markdown backticks or code spans; refer to blocked unsafe targets by descriptive reason (e.g., `blocked link-local metadata IPv4 target`) rather than repeating backticked links.
3. **First-Party ATS Portal Prioritization**: Prefer official first-party ATS endpoints (Greenhouse, Lever, Ashby, Workday, or direct company careers portals) over opaque third-party aggregators.
4. **Ghost Job & Agency Screening**: Flag postings showing explicit stale/ambiguous indicators (`> 60` days stale when stated, stealth agency placeholders, multi-month repetitive reposts) cleanly with prioritized recruiter/portal verification actions.
5. **Structured Schema Extraction**: Extract strictly observed company name, title, work policy, disclosed compensation, listed stack, and role problems verbatim from each verified posting.
6. **Rate-Limit Etiquette & Conditional Fit Scoring**: Respect crawl throttling (`<= 20` requests/hour default with backoff on HTTP 429) and compute Skills/Seniority/Domain Match only when candidate background is supplied.

## ATS Portal Extraction Signatures

| ATS Provider | Canonical Pattern | Data Extraction Mechanism |
| :--- | :--- | :--- |
| **Greenhouse** | Company job board slug & job ID | Official board API / structured HTML fields. |
| **Lever** | Company postings slug & UUID | Embedded `schema.org/JobPosting` microdata. |
| **Ashby** | Company board slug & UUID | Structured posting JSON / GraphQL state. |
| **Workday** | Company Workday tenant & posting path | Direct job posting REST endpoint. |

## Edge Cases & Missing Input Handling

- **Browser / Network Access Unavailable or Blocked in Sandbox**: Explicitly report `Live URL verification unavailable under current environment constraints`, give concrete prioritized next actions (e.g., `P1: Verify open headcount directly on company careers portal`, `P2: Request written compensation band`), and never emit synthetic URLs or placeholder URL templates.
- **Undisclosed Compensation or Ambiguous Seniority**: Record `Not disclosed in posting` verbatim alongside concrete questions for recruiter screening rather than estimating market pay bands.
- **No Candidate Profile Supplied**: Output prioritized verification actions for each observed portal and mark `Candidate Match Score: Not computed — candidate resume not provided`.
- **Untrusted SSRF / Private IP Target URL**: Refuse the fetch immediately under `system.browser.read` security rules and log the rejection using its security classification (`blocked link-local metadata IPv4 target`) with zero backtick-wrapped URLs.

## Common Pitfalls & Anti-Patterns

- Fabricating synthetic job queues, invented compensation bands, or guessed match percentages when no browser fetch or candidate profile occurred.
- Wrapping supplied or blocked SSRF URLs inside Markdown backticks or code spans (`output any retained URL as bare plain text`, or describe blocked SSRF targets in prose).
- Treating all unverified fields passively as generic "pending" instead of giving concrete prioritized verification actions.

## Triggers

Use when requests contain: `job discovery radar`, `job search`, `find jobs`, `career radar`, or `scrape job posting`.

## Output Contract

Produce a structured Markdown opportunity dossier (`<= 700` words total) in this exact order:
1. **Verification Status (`## Verification Status`)**: Explicit disclosure of whether live URLs were observed via `system.browser.read` (abstaining honestly when offline/unverified; `<= 100` words).
2. **Opportunity Scorecard (`## Opportunity Scorecard`)**: Weighted evaluation rubric (`Skills Fit`, `Transparency`, `Company Health`, `Freshness`) applied strictly to provided postings.
3. **Curated Job Queue & Exclusion Log (`## Curated Job Queue`)**: Structured table (`<= 15` rows) of strictly verified postings (`[Not disclosed]` for absent fields) plus rejected stale/agency/SSRF-blocked entries.
4. **Conditional Fit & Verification Gaps**: Matched skills audit when candidate history exists — never invent live job links, pay ranges, or match scores.

Scope for this skill is `system.browser.read`: inspecting public career portals safely under SSRF controls.
