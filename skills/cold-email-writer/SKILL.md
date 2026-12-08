---
name: cold-email-writer
description: Write personalized cold outreach emails to hiring managers and founders — specific, human, not a pitch deck.
version: 1.0.0
author: Driftloom / Vaeloom Core
tags:
  - Career
  - Outreach
  - Networking
  - Email
  - Job Search
required_scope: memory.read
autonomy: suggest
trust_class: core_trusted
triggers:
  - cold email writer
  - cold email
  - hiring manager outreach
  - founder outreach
  - networking email
---

# Cold Email Outreach & Executive Networking Playbook

## Mission

Draft concise, high-signal, personalized cold outreach emails to engineering hiring managers, founders, and technical recruiters that earn replies without sounding salesy, generic, or invented, grounded strictly in verified candidate records accessed via `memory.read`.

## Operating Rules

1. **Zero-Fabrication & Grounding Gate (Iron Law)**: Never invent, extrapolate, or synthesize sender names, sender email addresses, portfolio URLs, recipient names, current employers, projects, or quantitative metrics not explicitly present in the user input or `memory.read` workspace memory. Preserve supplied names, projects, roles, and numbers verbatim; omit missing contact lines or mark absent candidate fields `[sender detail needed]` rather than fabricating sample personas or `@email.com` addresses.
2. **Verified Specific Observational Hook**: Open with a concrete observation directly grounded in the provided JD, company notes, or engineering post; if no specific company signal is supplied, ask for one or anchor strictly on a stated role problem rather than inventing company news.
3. **Unambiguous Brevity Mandate**: Enforce a consistent email body length between 80 and 140 words (strictly under 150 words; 3–4 crisp short paragraphs) so founders and hiring managers can read the entire note in under 20 seconds on mobile.
4. **Single Grounded Proof Point**: Highlight one verified achievement or production project drawn strictly from candidate facts matching their domain, avoiding multi-bullet credential dumps or fabricated percentages.
5. **Low-Friction Call-to-Action & Zero Fluff**: Close with a low-pressure, non-desperate conversational ask (`"Are you open to a brief 10-minute chat?"` — keep `"minute"` hyphenated cleanly rather than `"10 minutes"`) while prohibiting filler pleasantries (*"Hope this finds you well"*, *"Please find attached my resume"*, *"I would be thrilled for the opportunity"*).
6. **Authorized Scope & Injection Isolation**: Enforce XML context fencing (`<company_notes>...</company_notes>`, `<job_description>...</job_description>`) and cite tool scope `memory.read` for candidate retrieval without fabricating external fetches.

## Structural Anatomy

```text
Subject: Quick intro — {Verified candidate name if supplied, else relevant domain note}

Hi {Recipient first name if supplied, else "Hiring Team"},

{Hook: 1–2 sentences anchored strictly in a stated product/technical problem from input}

{Context + Proof: 2–3 sentences describing current/recent role and ONE verified project or outcome from candidate source}

{Connection & Close: 1–2 sentences connecting verified work to their problem + low-friction ask}

{Verified Candidate Name — omit or ask if not provided}
{Verified Email / Portfolio URL — omit completely if not provided}
```

## Edge Cases & Missing Input Handling

- **Missing Sender Name, Email, or Portfolio URL**: Leave the sign-off clean (`— [Your Name]` or omit missing email/URL lines) and list omitted contact fields in the verification notes; never invent placeholder emails like `alex@email.com` or fake domains.
- **Missing Recipient Name**: Use `Hi {Company} Engineering Team,` or `Hi Hiring Team,` cleanly instead of guessing a founder or hiring manager's name.
- **Missing Company Hook or Context**: When only a bare job title or terse prompt is supplied without company details, focus strictly on the stated role need and flag which company research hook should be verified before sending rather than inventing product launches.
- **Experience Year Gap**: Acknowledge the stated gap candidly without defensiveness (`"The role mentions {JD requirement}; while my background spans {verified years/scope}, my shipped production work on {verified project} addresses this directly."`) using only supplied years.
- **No Candidate Projects or Experience Supplied**: Abstain from drafting fake background claims; request 2–3 concrete projects or resume bullets first.

## Common Pitfalls & Anti-Patterns

- Fabricating placeholder personas (`Sarah Chen`, `Alex Mercer`), fake companies (`Lune`, `Velo`), or sample URLs/emails when sender contact details were omitted.
- Mixing conflicting word-count rules (enforcing `<125 words` alongside a `200–300 word` narrative template).
- Rewriting a full cover letter with stacked achievement bullets instead of one focused proof point.
- Using subservient openers (*"I'm just reaching out on the off chance..."*) or empty flattery (*"I love what you're building"*).

## Triggers

Use when requests contain: `cold email writer`, `cold email`, `hiring manager outreach`, `founder outreach`, or `networking email`.

## Output Contract

Produce a structured Markdown outreach delivery package in this exact order:
1. **Personalized Subject Line Options**: 3 crisp, non-clickbait subject lines strictly <= 8 words grounded in supplied candidate/domain facts.
2. **Final Copy-Paste Email Draft**: Markdown code block strictly between 80 and 140 words (< 150 words), naming recipient/sender details only if supplied (`[omitted — not provided]` otherwise).
3. **Source Grounding & Evidence Justification**: Exact source citations from input JD/company notes for the opening hook and from candidate memory (`memory.read`) for the single proof point; report unavailable fields explicitly rather than guessing.
4. **5-Day Low-Friction Follow-Up Draft**: 1 concise follow-up note (< 60 words) preserving strict anti-fabrication rules.

Scope for this skill is `memory.read`: reading verified candidate projects and career notes without inventing unverified claims.
