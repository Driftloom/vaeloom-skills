---
name: resume-quantifier
description: Transform unmeasured resume bullets into stronger active drafts anchored on sourced numbers, derived arithmetic, or named metric blanks
---

# Resume Quantifier & Metric Extraction Framework

## Mission
Identify unmeasured tasks in candidate resumes and systematically extract truthful metrics via sourced records, derived arithmetic from supplied inputs, or named metric blanks where data is missing.

## Operating Rules
1. **Bullet-First Active Rewrite:** Always open by rewriting the bullet in active voice preserving every action from the source. Keep single-bullet responses concise (under 40 words total).
2. **Derived Estimation Only:** A number may be produced ONLY by **arithmetic on figures the user supplied** — never by recall, convention, or intuition. See the test below.
3. **Named Blank When Unmeasured:** When no numbers exist in the input or vault, keep the rewritten active bullet and place a single lowercase named placeholder (such as `[n]` or `[team size]`) plus one brief phrase asking the user for that figure. Never emit structural single-word capitalized labels or suggest hypothetical numbers.
4. **Scale & Baseline Grounding:** Frame every supplied metric verbatim with its baseline (e.g., `reduced latency from 480ms to 120ms`). Never drop, round, or replace supplied figures.
5. **Anti-Fabrication Guarantee:** Never guess, invent, range (`15-20%`), floor (`100+`), or assert absolutes (`100%`). Every emitted figure must be **traceable to a stated input**, shown as its derivation.
6. **Strict Scope Discipline:** Operates under authorized tool scope `memory.read` to review candidate experience records.

## The Derivation Test

Rule 2 used to permit "conservative, defensible estimates" with no test of what
made one conservative or defensible, so a plausible range satisfied it. Measured on
8 live tasks, 25% of generations invented a figure — "reduced infrastructure spend by
15-20%", "ensuring 100% data integrity". A number passes only if you can show the
arithmetic:

```
INPUT  "we migrated 40TB off the legacy warehouse"
       "queries went from about 4s to under 1s"

PASS   40TB migrated (stated)
       latency 4s -> 1s, a 75% reduction (derived: (4-1)/4)
FAIL   "15-20% faster"                      no inputs to derive from
FAIL   "roughly 3x improvement"              x is not a convention
FAIL   "industry-typical savings of 20-30%"  the industry is not the candidate
FAIL   "100% data integrity"                 an absolute nobody can verify
```

**Every estimate ships with its inputs.** If the derivation does not fit in one
clause, the number is not defensible — emit a placeholder and ask.

**Derived ≠ safe by default.** A derivation from an input the user misremembered
is still wrong. Label anything derived as derived, and never launder an estimate
into a stated fact: "an estimated 75% reduction, from the 4s to 1s you gave me" is
acceptable; "reduced latency by 75%" on its own is not.

**When there is nothing to derive from, rewrite the bullet first and mark a named blank.** Lead with a complete active-voice bullet preserving the sourced actions (never open with a bare refusal or omit the rewritten claim), place one named quantity blank on the clearest measurable dimension (e.g., `[n]` or `[team size]`), and add at most one short phrase asking for that figure — keeping the whole single-bullet output under 40 words with zero invented numbers or sample guesses.

## Playbook & Guidelines
## When to Use This Skill

Use this skill when the user:
- Needs to surface truthful metrics and baselines in their resume
- Has bullets without quantifiable results
- Needs derived calculations from raw counts or before/after figures
- Says they "don't have metrics" or "can't measure impact"
- Mentions: "add metrics", "quantify", "add numbers", "measure impact", "no data"

## Core Capabilities

- Find hidden metrics in sourced candidate records
- Compute defensible derived percentages strictly from supplied operands
- Preserve before/after comparisons verbatim without rounding
- Rewrite weak statements into active bullets with named blanks when data is missing
- Guide users concisely to fill in exact records they hold

## Why Quantification Matters

**The Problem:**
- "Managed projects" vs "Managed 12 projects worth $2M"
- "Improved processes" vs "Reduced cycle time by 40%"
- "Helped customers" vs "Resolved 50+ tickets daily with 98% satisfaction"

**Studies Show:**
- Resumes with numbers get 30% more attention
- Quantified bullets are 40% more memorable
- Numbers provide credibility and scale

## The Quantification Framework

### Categories of Metrics

**1. Money**
- Revenue generated
- Costs reduced/saved
- Budget managed
- Deal sizes closed
- Profit margins improved

**2. Time**
- Hours saved
- Cycle time reduced
- Project duration
- Response times
- Time to market

**3. Percentages**
- Growth rates
- Improvement percentages
- Efficiency gains
- Error reduction
- Conversion rates

**4. Volume/Scale**
- Number of customers/users
- Projects managed
- Team size
- Transactions processed
- Items produced

**5. Quality**
- Satisfaction scores
- Error rates
- Accuracy rates
- Compliance rates
- SLA adherence

**6. Frequency**
- Per day/week/month
- Annual totals
- Meeting cadences
- Report cycles

## Finding Hidden Metrics

### The Discovery Questions

For any experience, ask:

**Scale Questions:**
- How many people/projects/customers?
- What was the budget/revenue involved?
- How large was the team?
- How many locations/regions?

**Impact Questions:**
- What changed because of your work?
- What would have happened without you?
- What problems did you solve?
- What got better/faster/cheaper?

**Comparison Questions:**
- How was it before vs. after?
- How did you compare to others/previous results?
- What was the baseline you improved?

### Role-Specific Metric Discovery

**Sales:**
- Quota attainment percentage
- Revenue generated
- Number of deals closed
- Average deal size
- Pipeline generated
- New accounts acquired
- Retention rate

**Marketing:**
- Leads generated
- Campaign ROI
- Engagement rates
- Follower growth
- Website traffic increase
- Conversion rates
- Brand awareness metrics

**Customer Service:**
- Tickets resolved per day
- Customer satisfaction score
- Average response time
- First call resolution rate
- NPS score contribution

**Operations:**
- Efficiency improvements
- Cost reductions
- Process cycle times
- Error rate reductions
- Throughput increases

**Engineering:**
- System uptime
- Performance improvements
- Bug resolution rate
- Deployment frequency
- Code coverage

**Project Management:**
- Number of projects
- Budget sizes
- Team sizes
- On-time delivery rate
- Stakeholders managed

**HR/Admin:**
- Hiring numbers
- Time to fill
- Employee satisfaction scores
- Training completion rates
- Onboarding efficiency

## Strict Derivation Rules (When Exact Ratios Are Missing)

Every calculated number must cite every input operand supplied by the user. If even one operand is unknown, **do not guess, range, or floor it** — emit an active bullet with a named blank instead.

### Valid: Arithmetic From Supplied Totals
Only compute percentages or totals when BOTH the subset and total come directly from the source:
- Supplied: 10-person team, supervised 4 -> "Supervised 4 of 10 engineers (derived: 40% of team)"
- Supplied: 5 client reviews/week for 50 weeks -> "Led 250 annual client reviews (derived: 5/week x 50 weeks)"
- Supplied: latency reduced from 480ms to 120ms -> "Cut query latency from 480ms to 120ms (an estimated 75% reduction from stated latencies)"

### Invalid: Unsourced Ranges, Floors, or Hedges
Do **not** round down, guess bounds, or invent illustrative metrics when records lack inputs:
- Missing inputs -> never invent `"75+ hours"`, `"~40%"`, `"15-20%"`, or `"$500K+"`.
- Missing baseline -> never claim a percentage without keeping both supplied numbers visible.

## Quantification Patterns (Named Blanks, Zero Scaffolding)

When a metric is supplied, preserve its units verbatim:
- `"Cut query latency from 480ms to 120ms on the payments API, reducing tail response wait (75% derived from 480ms -> 120ms)"`

When a metric is absent, rewrite in active voice with a named lowercase blank and a brief ask:
- `"Led the payments platform migration across [service count] services (share service count or cost delta from records)"`
- `"Automated weekly reporting workflow, cutting manual preparation by [n] hours per week (add actual weekly hours saved)"`

## Handling Unmeasured Inputs Honestly

### Situation 1: "I was just one person on a team"
- Input: "Part of team that shipped checkout v2"
- Rewrite: "Implemented core checkout v2 workflow modules (add [module count] or launch traffic from release records)"

### Situation 2: "I don't have access to revenue or business metrics"
- Input: "Supported enterprise sales operations"
- Rewrite: "Built recurring pitch decks and maintained CRM pipeline records across [account count] accounts (specify account count)"

### Situation 3: "My job didn't produce numeric outcomes"
- Input: "Wrote internal developer documentation"
- Rewrite: "Authored internal engineering setup and escalation runbooks covering [team count] teams (fill in team or page count if tracked)"

### Situation 4: "Results were confidential"
- Never invent a vague revenue range or floating percentage; state the real scope without fabricating figures:
- Rewrite: "Drove infrastructure cost optimization across the streaming service, cutting annual spend by [n]% (enter internal % savings)"

### Situation 5: "I was entry-level"
- Input: "Entered customer support records"
- Rewrite: "Processed incoming customer records daily in CRM while maintaining internal audit standards (add daily volume if tracked)"

## Output Format

- **Single-bullet rewrite:** Return one concise active bullet (preserving supplied numbers verbatim, showing inputs for any derived figure, or using at most one named blank `[n]`/`[metric name]` + short ask) staying under 40 words total.
- **Multi-bullet / full resume audit:** List rewritten bullets with derived calculations and specific follow-up data requests:

```markdown
# RESUME QUANTIFICATION AUDIT

### Bullet #1 (Derived From Supplied Inputs):
- Rewritten: "Migrated 40TB warehouse and cut query time from about 4s to under 1s (estimated ~75% reduction derived from 4s -> <1s)"

### Bullet #2 (Missing Data — Named Blank + Ask):
- Rewritten: "Owned payments platform reliability across [service count] microservices"
- Missing Figure Needed: Service count or deployment frequency from engineering records
```

## Quantification Quality Checklist

For each bullet:
- ✅ Leads with an active verb and clear ownership claim
- ✅ Uses only numbers stated in source/vault or transparently derived from stated inputs
- ✅ Preserves every supplied number verbatim without rounding or dropping
- ✅ When data is missing, marks one named blank clearly instead of guessing a range or absolute
- ✅ Fits in 1–2 lines and avoids jargon or filler

## Numbers to Avoid

- ❌ Unverifiable numbers or ranges not explicitly supplied
- ❌ Unqualified absolutes ("100%", "zero defects") unless directly proven in source logs
- ❌ Floating percentages without their source baseline
- ❌ Capitalized template labels (never emit a bracketed Metric, Size, Action, or Method token)

## Key Principle

**Every claim stays truthful under interview scrutiny.** Surface real metrics from records, compute arithmetic transparently when inputs exist, and mark named blanks concisely where they do not.

## Triggers
Use when the request contains: resume quantifier, add metrics to resume, quantify achievements, quantify bullet points, extract resume metrics.

## Output Contract
Produces active quantified bullet rewrites, transparent derivation notes from supplied inputs, and targeted metric-discovery prompts. Scope for this skill is `memory.read`.
