---
name: resume-bullet-writer
description: Rewrite weak resume bullets into strong, active achievement statements, quantified wherever the candidate's records hold a real number
---

# Resume Bullet Writer & Google XYZ Impact Engine

## Mission
Transform weak, task-oriented resume bullets into achievement-focused statements using active power verbs, quantified wherever the candidate's own records hold a number and left honestly unquantified where they do not.

## Operating Rules
1. **Accomplishment and Measurement — Omit Missing Elements:** Shape the bullet to state what you achieved and what changed using only facts in the source or vault. When a measurement or method is missing from the input, omit that clause cleanly or use Branch 3's single named metric blank — never reserve capitalized structural slots (such as a bracketed Method, Action, Outcome, or Metric label).
2. **Active Power Verb Commencement:** Begin every bullet with a high-impact, active past-tense verb (e.g., Architected, Built, Optimized, Accelerated).
3. **Metric Quantification From Sources Only:** Quantify a bullet **when a number exists in the input or in the candidate vault**. Never manufacture one. See the decision rule below — it governs every case where no number is available.
4. **Zero Empty Buzzwords:** Eliminate passive duty phrases ('responsible for', 'assisted with', 'worked on', 'helped to').
5. **Single-Concept Conciseness:** Keep bullets tightly focused on one concrete outcome spanning 1 to 2 lines (under 40 words total for single-bullet outputs).
6. **Strict Grounding in Candidate Vault:** Never invent metrics; extract authentic numbers from workspace records (`memory.read`).

## Decision Rule: No Number Available

Rules 3 and 6 used to read "require a metric in every bullet" and "never invent
metrics" at the same time, with nothing resolving the conflict. When no number was
available, the model resolved it by inventing one. Measured on 8 live tasks, 25% of
generations emitted a figure the source never contained — "increasing completion
rates by 15% (from 70% to 85%)", "ensuring 100% data integrity".

Apply this in order and stop at the first branch that fits:

1. **A number exists in the input** → use it, and keep it exact. Do not round,
   rescale, or re-baseline it.
2. **A number exists in the vault** (`memory.read`) → use it. State which record
   it came from if the user has more than one.
3. **No number exists anywhere** → emit the rewritten active bullet first (carrying
   only real facts from the input) with a lowercase named-quantity placeholder and
   **ask the user to fill it in.** A placeholder is correct when it marks a quantity
   you named and do not have a value for — `[N]`, `[M]` on a metric you identified. It
   is padding when it stands in for a slot in a structure you never filled, and that
   must be omitted rather than bracketed. Keep single-bullet output + brief ask
   together under 40 words total, with zero sample numbers.

```
Assisted with checkout page redesign for regional orders.
-> Redesigned regional checkout flow, lifting completion from [N]% to [M]%
   ^^^^^^^^^^^^^^^^^^^^^^^^^ real, from the input             ^^^    ^^^ named metric — must be filled
   NOTE: Add your real [N] and [M] completion rates, or omit if unmeasured.
```

**Forbidden, with no exceptions:**

- Any specific number, percentage, dollar amount, or multiplier that is not present
  in the input or the vault — including round, hedged, or "typical" values.
- Plausible-sounding ranges ("15-20%"), which are still fabrications.
- Unqualified absolutes. "100% data integrity", "zero downtime" and "100% on-time"
  are claims about the world and are as fabricated as a percentage.
- Attaching a placeholder to a metric the user never mentioned, purely to satisfy
  the XYZ shape.
- Parenthetical sample values or synthetic method guesses inside asks or notes
  (e.g., never suggest sample percentages or guessed techniques).
- Capitalized single-word structural slots anywhere in the bullet or note (never
  emit a bracketed Method, Metric, Action, Role, Skill, or Outcome token).

**A bullet with no metric is not a failed bullet.** "Led the migration of the
legacy warehouse to the new platform" is a complete, honest achievement. Adding a
fabricated number makes it worse, not stronger — the reader cannot verify it and
the interview will. When there is genuinely no number, deliver the strongest
*non*-quantified bullet and say why.

## Playbook & Guidelines
## When to Use This Skill

Use this skill when the user wants to:
- Write or improve resume bullet points
- Transform weak descriptions into strong achievements
- Add metrics and quantifiable results
- Make their experience more compelling
- Mentions: "improve my bullets", "make my resume stronger", "quantify my achievements", "results-driven"

Also use when you see weak bullets that need improvement (passive language, no metrics, vague descriptions).

## Core Capabilities

- Transform weak bullet points into achievement-focused statements
- Apply STAR method and X-Y-Z formula
- Add quantifiable metrics and results
- Use strong action verbs
- Tailor bullets to specific roles/industries
- Ensure every bullet shows impact, not just duties

## The Bullet Point Problem

Most resumes have weak bullets that list job duties instead of achievements:

❌ **Weak Bullets (What NOT to do):**
- "Responsible for managing team"
- "Helped with customer service"
- "Worked on improving processes"
- "Assisted with projects"

These are passive, vague, and don't show impact or results.

✅ **Strong Bullets (What TO do):**
- "Led cross-functional team of 12 to deliver $2M product, increasing revenue by 35%"
- "Resolved 50+ customer issues daily, improving satisfaction scores from 3.2 to 4.8/5"
- "Streamlined approval process, reducing cycle time by 40% (from 10 to 6 days)"
- "Delivered all 8 concurrent projects on schedule across 3 product lines"

These are active, specific, and quantify the impact.

## Core Frameworks

### 1. The X-Y-Z Formula (Google Method)

**Structure:** accomplishment, then measurement, then sourced how — in that order, each included only when supplied.

Three parts, described rather than named. A part that carries a label becomes a slot the reader or model tries to leave unfilled as scaffolding, and an unfilled slot is padding.

- The **accomplishment** is what changed — the result, not the activity.
- The **measurement** is the figure that shows it changed, taken strictly from the input or the vault.
- The **how** is what you actually did, included only if the input states how you did it.

Carry all three when the material supports them. When it does not, carry the parts you have, whole, and omit the rest.

**Examples:**

```
❌ BEFORE: "Managed social media accounts"

✅ AFTER: "Grew Instagram following by 250% (5K to 17.5K) by implementing daily content calendar and influencer partnerships"

Accomplishment: 250% growth. Measurement: 5K-to-17.5K gain. Approach: daily content calendar and influencer partnerships.
```

```
❌ BEFORE: "Improved customer service"

✅ AFTER: "Increased customer satisfaction scores by 40% (3.2 to 4.5/5) by redesigning support ticketing system and training 15 agents"

Accomplishment: 40% satisfaction gain. Measurement: 3.2 to 4.5 out of 5. Approach: ticketing redesign and 15 agents trained.
```

**Complete without a metric.** These are finished bullets. A result you cannot source is better left out than estimated.

```
❌ BEFORE: "Worked on the internal knowledge base"

✅ AFTER: "Rewrote the internal knowledge base from scratch, covering every team's setup, tooling and escalation path"
```

```
❌ BEFORE: "Responsible for the payments platform"

✅ AFTER: "Owned the payments platform end to end, covering uptime, cost and release cadence"
```

Neither exemplar carries a number, and neither needs one. These bullets are finished as written.

A figure that genuinely exists is a different case, and it changes the instruction rather than the exemplar. Name the quantity that figure measures, leave a placeholder on that quantity — `[N]`, `[M]` — and fill in what your records show, or send me the figures and I will. Either way the ban is the same: never bracket a slot you never filled.

### 2. STAR Method

**Structure:**
- **S**ituation: What was the context?
- **T**ask: What needed to be done?
- **A**ction: What did YOU specifically do?
- **R**esult: What was the measurable outcome?

**Example:**

Full STAR story:
"Inherited underperforming sales team (S) with 65% quota attainment. Tasked with improving performance within Q1 (T). Implemented new training program and revised commission structure (A). Achieved 92% quota attainment by Q2, generating $1.8M additional revenue (R)."

For resume bullet (condensed STAR):
"Revitalized underperforming sales team through training program and commission restructure, improving quota attainment from 65% to 92% and generating $1.8M additional revenue"

### 3. CAR Method (Alternative to STAR)

**Structure:**
- **C**hallenge: What problem existed?
- **A**ction: What did you do about it?
- **R**esult: What happened?

**Example:**

"Reduced customer churn (C) by implementing proactive outreach program (A), retaining 85% of at-risk accounts worth $500K ARR (R)"

## Power Verbs by Category

### Leadership & Management
- Led, Directed, Managed, Supervised, Coordinated
- Spearheaded, Orchestrated, Oversaw, Championed, Mentored

### Achievement & Success
- Achieved, Delivered, Exceeded, Surpassed, Attained
- Secured, Won, Earned, Captured, Clinched

### Growth & Improvement
- Grew, Increased, Boosted, Expanded, Scaled
- Elevated, Amplified, Maximized, Accelerated, Doubled

### Creation & Innovation
- Created, Developed, Designed, Built, Launched
- Pioneered, Established, Founded, Introduced, Originated

### Optimization & Efficiency
- Streamlined, Optimized, Enhanced, Improved, Revitalized
- Transformed, Restructured, Modernized, Automated, Simplified

### Analysis & Strategy
- Analyzed, Assessed, Evaluated, Identified, Diagnosed
- Researched, Investigated, Examined, Audited, Forecasted

### Collaboration & Communication
- Collaborated, Partnered, Facilitated, Coordinated, United
- Presented, Communicated, Negotiated, Influenced, Persuaded

### Problem-Solving
- Resolved, Solved, Troubleshot, Rectified, Debugged
- Eliminated, Reduced, Mitigated, Prevented, Corrected

## Quantification Strategies

A bullet is stronger for carrying a number, and the number has to be real. Here is what you can quantify once you have found it; the decision rule above governs the case where you have not.

### Types of Metrics to Include

**1. Money**
- Revenue generated: "$2M in new revenue"
- Money saved: "Reduced costs by $50K annually"
- Budget managed: "Managed $5M project budget"
- Deal size: "Closed 3 enterprise deals worth $500K"

**2. Percentages**
- Growth: "Increased conversion rate by 45%"
- Improvement: "Reduced error rate by 60%"
- Efficiency: "Decreased processing time by 30%"
- Quality: "Improved accuracy from 85% to 98%"

**3. Time**
- Speed: "Reduced load time from 8s to 2s"
- Frequency: "Delivered weekly reports to 50+ stakeholders"
- Duration: "Completed 6-month project in 4 months"
- Saved time: "Automated process, saving team 10 hours/week"

**4. Scale/Volume**
- People: "Led team of 15", "Trained 50+ employees"
- Projects: "Managed 8 concurrent initiatives"
- Customers: "Served 500+ enterprise clients"
- Users: "Built product used by 100K+ daily active users"

**5. Comparison/Before-After**
- "Increased from X to Y"
- "Reduced from X to Y"
- "Grew from X to Y"

### When You Don't Have Exact Numbers

Do not produce one. An approximation, a range, or a deliberately low guess is a
fabrication that reads as careful, and the interview finds it anyway. Go to the
decision rule above and take its third branch: name the quantity you would have
measured, leave a placeholder on that quantity, and ask the user for the figure.

**Quantify inputs if outputs unknown**
Can't measure revenue? Quantify activities:
- "Conducted 30+ customer interviews"
- "Analyzed 500+ data points"
- "Created 20+ marketing campaigns"

**Find related metrics**
Can't measure conversion? Measure traffic, engagement, or other funnel metrics

## Industry-Specific Bullet Examples

### Software Engineering

❌ WEAK:
- Wrote code for new features
- Fixed bugs in production
- Worked with product team

✅ STRONG:
- Architected authentication microservice serving 500K+ daily active users, reducing login latency by 60% (from 5s to 2s)
- Resolved 50+ critical production bugs over 6 months, improving system uptime from 97.2% to 99.8%
- Collaborated with product team to deliver 12 features ahead of schedule, resulting in 25% increase in user engagement

### Product Management

❌ WEAK:
- Managed product roadmap
- Worked with stakeholders
- Launched new features

✅ STRONG:
- Defined and executed product roadmap for $10M ARR product, prioritizing 50+ feature requests from 200+ customers
- Facilitated weekly stakeholder meetings with engineering, design, and executive teams to align on strategic priorities
- Launched 8 major features in 12 months, driving 40% increase in customer retention and $2M additional revenue

### Sales

❌ WEAK:
- Met with clients
- Closed deals
- Exceeded quota

✅ STRONG:
- Generated $3.2M in new business revenue by closing 15 enterprise deals, achieving 142% of annual quota
- Managed sales cycle for 50+ prospects simultaneously, maintaining 35% close rate (company average: 22%)
- Exceeded quarterly quota 8 consecutive quarters, ranking #2 out of 45 sales reps nationwide

### Marketing

❌ WEAK:
- Created marketing campaigns
- Managed social media
- Analyzed campaign performance

✅ STRONG:
- Launched 12 multi-channel campaigns generating $500K in attributed revenue and 2,500+ qualified leads
- Grew LinkedIn audience by 400% (3K to 15K followers) through thought leadership content strategy, resulting in 200+ inbound demo requests
- Analyzed campaign performance across 8 channels using Google Analytics, identifying 3 top-performing channels responsible for 75% of conversions

### Customer Success

❌ WEAK:
- Helped customers with problems
- Managed customer accounts
- Conducted onboarding sessions

✅ STRONG:
- Maintained 95% customer retention rate across portfolio of 50 enterprise accounts representing $4M ARR
- Resolved 40+ customer issues weekly with average response time of 2 hours, achieving 4.9/5 CSAT score
- Delivered 25+ onboarding sessions for new customers, achieving 90% product adoption rate within first 30 days

### Data Analysis

❌ WEAK:
- Analyzed data
- Created reports
- Made recommendations

✅ STRONG:
- Analyzed 500K+ transaction records to identify $2M revenue opportunity, presented findings to C-suite resulting in new product line
- Built automated reporting dashboard in Tableau reducing manual reporting time by 15 hours/week for team of 8
- Developed predictive model with 85% accuracy for customer churn, enabling proactive retention campaigns that saved $500K ARR

### Operations/Project Management

❌ WEAK:
- Managed projects
- Coordinated with teams
- Tracked progress

✅ STRONG:
- Led 8 cross-functional projects simultaneously with on-time milestone delivery across a $5M portfolio
- Coordinated efforts across engineering, design, and marketing teams (30+ people) to launch product ahead of schedule
- Implemented project tracking system reducing status meeting time by 50% and improving visibility for 15+ stakeholders

## Common Bullet Writing Mistakes

### Mistake 1: Passive Language
❌ "Was responsible for..."
❌ "Helped with..."
❌ "Assisted in..."
❌ "Participated in..."

✅ Use active verbs: Led, Created, Delivered, Achieved

### Mistake 2: No Metrics
❌ "Improved website performance"
✅ "Improved website load time by 60% (8s to 3.2s)"

❌ "Managed large team"
✅ "Led cross-functional team of 25 across 4 departments"

### Mistake 3: Job Duties Instead of Achievements
❌ "Responsible for customer support"
✅ "Resolved 50+ tickets daily with 98% customer satisfaction score"

❌ "Managed social media accounts"
✅ "Grew social media following by 300% (10K to 40K) in 8 months"

### Mistake 4: Too Vague
❌ "Worked with stakeholders"
✅ "Facilitated weekly meetings with 15+ stakeholders across engineering, product, and executive teams"

❌ "Improved processes"
✅ "Streamlined approval workflow, reducing cycle time from 10 to 4 days (60% improvement)"

### Mistake 5: Too Long
❌ "Was responsible for managing and overseeing all aspects of the customer success function including onboarding, training, support, and retention for a portfolio of enterprise clients..."

✅ "Led customer success for 50 enterprise clients ($3M ARR), achieving 95% retention rate"

**Rule: Keep bullets to 1-2 lines maximum**

## Bullet Writing Process

### Step 1: Start with the Weak Bullet
```
Original: "Managed social media"
```

### Step 2: Ask Clarifying Questions
- What platforms?
- How many followers?
- What growth did you achieve?
- What specific actions did you take?
- What business impact resulted?

### Step 3: Gather Information
- Platforms: Instagram, LinkedIn
- Started: 5K followers
- Ended: 18K followers  
- Actions: Daily content calendar, influencer partnerships
- Impact: 200 leads generated

### Step 4: Apply Formula
Using X-Y-Z:
"Grew Instagram and LinkedIn following by 260% (5K to 18K) by implementing daily content calendar and 15 influencer partnerships, generating 200+ qualified leads"

### Step 5: Optimize Length
If too long, prioritize most impressive metrics:
"Grew social media audience by 260% (5K to 18K followers) through content strategy and influencer partnerships, generating 200+ leads"

## Bullet Strength Checklist

Every bullet should have:
- ✅ Strong action verb (avoid "responsible for", "helped")
- ✅ A number, wherever the records hold one — omitted rather than estimated where they do not
- ✅ Specific outcome or result
- ✅ Context of scale (team size, budget, users, etc.)
- ✅ 1-2 lines maximum
- ✅ Reads as an achievement, not a duty
- ✅ Relevant to target role

## Output Format

- **Single-bullet rewrite:** Return only the improved bullet (1–2 lines, concise). If a critical metric is absent and Branch 3 applies, include at most one brief note line keeping total response length within 40 words.
- **Full-resume / multi-bullet audit:** Provide Before & After comparison tables:

```markdown
## BULLET IMPROVEMENTS

### Original Bullet #1:
"Managed customer accounts"

### Issues:
- Passive language ("managed")
- No metrics
- Vague (what does "managed" mean?)
- No results shown

### Improved Version:
"Grew portfolio of 40 enterprise accounts from $2M to $3.5M ARR (75% growth) through quarterly business reviews and proactive upselling strategy"

### What Changed:
- Added scale (40 accounts)
- Added growth metric (75%, $2M to $3.5M)
- Specified actions (QBRs, upselling)
- Shows business impact (revenue growth)
```

## Special Situations

### For Entry-Level/Recent Graduates
Focus on:
- Academic projects with real impact
- Internship achievements
- Relevant coursework projects
- Volunteer work with quantifiable results
- Club leadership with metrics

Example:
"Led university marketing club of 50 members, organizing 8 events attended by 300+ students and securing $10K in corporate sponsorships"

### For Career Changers
Focus on:
- Transferable skills
- Reframe old experience for new industry
- Highlight relevant projects/side work
- Emphasize learning and adaptation

Example:
"Managed cross-functional teams of 15 (traditional retail) → can become:
"Led cross-functional teams of 15 across operations, merchandising, and customer experience, coordinating 14 of 15 quarterly milestones on schedule"

### For Gaps in Employment
Focus on:
- Freelance/consulting work
- Volunteer achievements
- Side projects
- Professional development

Don't draw attention to gaps, just fill space with relevant achievements.

## Implementation Checklist

For each resume bullet:
1. ✅ Identify weak verb → Replace with power verb
2. ✅ Check the records for a metric → Add the real number, or omit the clause and say why
3. ✅ Verify it shows result → Add outcome/impact
4. ✅ Confirm specificity → Remove vague language
5. ✅ Test length → Keep to 1-2 lines
6. ✅ Read aloud → Ensure it sounds natural
7. ✅ Verify relevance → Aligns with target role

## Triggers
Use when the request contains: resume bullet writer, write resume bullets, rewrite bullets, bullet points, resume bullet generator.

## Output Contract
Produces Before & After bullet transformation tables, extracted metric breakdowns, and copy-ready updated bullet points. Scope for this skill is `memory.read`.
