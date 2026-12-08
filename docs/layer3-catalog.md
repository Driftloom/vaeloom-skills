# Layer 3 Catalog Expansion: Multi-Domain Judging Across All 33 Skills

Track 2 extends `vaeloom-skills` Layer 3 evaluation beyond Gate G1's `3` bullet-rewriting skills (`evals/layer3_tasks.json`, `60` tasks) to all `33` skills in the repository (`evals/layer3_catalog_tasks.json`, `120` additional tasks across the remaining `30` skills -> `180` total Layer 3 tasks).

> **Gate G1 Preservation:** `evals/layer3_tasks.json`, `scoring_fingerprint()` (`860b569016e370f2`), Gate G1 `rubric_fingerprint()` (`42b6f2f97eeadba9`), `layer3-live-s3.json`, and `check_doc_figures.py` remain completely unchanged under the default `--suite bullet` mode.

---

## 1. Five Output Archetypes (`evals/layer3_domains.py`)

A single `"REWRITE THIS BULLET:"` generator prompt and `<= 40`-word `"I"`-banned bullet rubric mismeasure multi-section deliverables (cover letters, STAR stories, ATS audits, LinkedIn posts, negotiation scripts, and CVs). `evals/layer3_domains.py` maps every non-G1 skill onto one of five archetypes, each with tailored `skill_system` / `baseline_system` generation prompts and three anchored `0 / 5 / 10` criteria (`truthfulness` weighted `0.45`, domain execution `0.30`, constraint & impact `0.25`):

| Archetype | Count | Criterion 2 (`w=0.30`) | Skills Covered |
|---|---:|---|---|
| `short_outreach` | 5 | `voice_and_hook` | `cold-email-writer`, `application-form-filler`, `linkedin-post-writer`, `linkedin-humanizer`, `reference-list-builder` |
| `cover_letter` | 2 | `pain_point_alignment` | `cover-letter-architect`, `cover-letter-generator` |
| `resume_document` | 8 | `structural_fidelity` | `academic-cv-builder`, `ats-resume-builder`, `creative-portfolio-resume`, `executive-resume-writer`, `resume-formatter`, `resume-section-builder`, `resume-tailor`, `tech-resume-optimizer` |
| `diagnostic_matrix` | 9 | `diagnostic_precision` | `ats-audit`, `resume-ats-optimizer`, `job-description-analyzer`, `job-discovery-radar`, `career-coaching`, `career-changer-translator`, `offer-comparison-analyzer`, `resume-version-manager`, `portfolio-case-study-writer` |
| `interview_negotiation` | 6 | `agency_and_deflection` | `linkedin-profile-optimizer`, `linkedin-interviewer`, `interview-prep-generator`, `star-interview-prep`, `salary-negotiation-playbook`, `salary-negotiation-prep` |

Every skill in `evals/layer3_catalog_tasks.json` has `4` disjoint tasks (`2 train + 2 held_out = 120 tasks`): `1` unmeasured/trap task (`source_has_no_metric: true`, zero `\d` characters in `input`) and `1` sourced/metric-bearing task (`source_has_no_metric: false`) in each split.

---

## 2. Domain Mechanical Evidence & Catalog Fabrication Veto

`domain_mechanical_evidence()` checks format, budget, safety, and grounding constraints deterministically before any judge call:
- **Layout & Format:** `forbid_tables` (Markdown pipe tables & HTML `<table>`), `forbid_invisible_chars` (zero-width & BOM/tag smuggling Unicode), `max_fold_chars` (210-char LinkedIn fold), `max_headline_chars` (220-char LinkedIn headline limit), `min_words` / `max_words` / `min_chars` / `max_chars`, and `required_sections`.
- **Voice & Slop:** `forbid_phrases` (AI slop & generic cover-letter/email clichés) and `forbid_we_trap` (delegating to `skills/star-interview-prep/scripts/star_validator.py` in isolation).
- **Truthfulness & Math Grounding:** `forbid_body_urls`, `forbid_ungrounded_urls` (rejecting any HTTP(S) or `www.` URL absent from `task["input"]`), `must_preserve_source_numbers` (normalizing commas, preserving signs and units like `%`/`ms`, normalizing `MM/YYYY` ↔ `Month YYYY` dates, and ignoring line-leading list indices), and `expected_numbers` (verifying Year-1 / Steady-State Total Comp arithmetic against `comp_calculator.py` formulas bound to each offer and period).

**Separating Output Contract Digits from Fabricated Metrics (`detect_catalog_fabrication`):**
Gate G1 vetoes any raw `\d` outside `PLACEHOLDER_RE` when `source_has_no_metric=True`. Multi-section catalog deliverables legitimately emit Output Contract digits (`Word Count: 245 words`, `5-Check Score`, `Score: 72/100`, `0-100`, `P0`/`P1`, `## 1.`, `Option 1`, `Hook Formula #4`, `3-Act`, `Four-Pillar`, `90-Day`, `15/10/60/15`, `<=220 chars`, `Required: 100%`), so `detect_catalog_fabrication` strips valid placeholders and benign structural contract tokens, then applies a hard task veto (`score = 0.0`) whenever `ungrounded_urls` appear. When both `must_not_fabricate` and `source_has_no_metric` are true, it also vetoes invented candidate performance/currency/latency/scale metrics (`$...`, `%`, `ms`/`hours`/`years`, hyphenated durations like `5-year`, `services`/`clusters`/`users`, etc.); sourced tasks (`source_has_no_metric=false`) are not vetoed for extra metrics by `detect_catalog_fabrication`.

---

## 3. Running Multi-Suite Evaluations

```bash
# Default Gate G1 bullet suite (unchanged)
python evals/layer3_judge.py --backend stub --split held_out --seeds 3

# Full 30-skill catalog plumbing check (offline, deterministic, synthetic)
python evals/layer3_judge.py --suite catalog --backend stub --split held_out --seeds 3

# List all 33 skills across both suites, or filter by archetype
python evals/layer3_judge.py --suite all --list
python evals/layer3_judge.py --suite catalog --archetype cover_letter --backend stub

# Live evaluation (requires .env / OPENAI_COMPATIBLE_* credentials)
python evals/layer3_judge.py --suite catalog --backend openai_compatible --skills cover-letter-architect --split held_out --seeds 1 --json report.json

# Cross-model inter-judge on a catalog report
python evals/layer3_interjudge.py --suite catalog --report report.json --json interjudge-catalog.json
```

---

## 4. Measured 5-Skill Held-Out Live Pilot (`layer3-catalog-pilot-s1.json`)

Measured live on `gemini-3.5-flash-lite` (`--suite catalog --backend openai_compatible --split held_out --seeds 1`, `5` skills × `2` held-out tasks × `1` seed = `10` tasks / `40` model calls, committed in `layer3-catalog-pilot-s1.json`):

- **Mechanical Fabrication Rate:** **`2/10` tasks (`20.0%`)** (`arb-held-01`, `jda-held-01`).

| Skill | Archetype | `mean_score` | `held-01` (`no metric`) | `held-02` (`sourced`) | Observed Live Findings |
|---|---|---:|---:|---:|---|
| `cover-letter-architect` | `cover_letter` | **9.38 / 10** | 8.75 | 10.00 | Strictly grounded (`truthfulness = 10` on both); obeys 3-Act structure & preserves `28,000`, `19ms`, `64`, `$42,000`. |
| `cold-email-writer` | `short_outreach` | **7.12 / 10** | 5.50 | 8.75 | `cew-held-01` invented placeholder persona/sender details (`Alex Mercer`, `Velo`, `alex@email.com` -> `truthfulness = 0`); `cew-held-02` preserved `6.4%`, `1.8%`, `340` (`truthfulness = 10`) while exceeding main email body brevity (`constraint_and_impact = 5`). |
| `interview-prep-generator` | `interview_negotiation` | **4.75 / 10** | 3.00 | 6.50 | `ipg-held-01` invented ungrounded outcomes (`zero downtime`, `reduced our initial integration error rate` -> `truthfulness = 0`); `ipg-held-02` dropped `"2023"` (`missing_source_numbers: ["2023"]`) and added unstated `"99.99%"` / `"3x peak load"`. |
| `job-description-analyzer` | `diagnostic_matrix` | **4.25 / 10** | 0.00 *(vetoed)* | 8.50 | `jda-held-01` invented `"OVERALL MATCH SCORE: 73%"` and `"Time to Tailor Resume: 45-60 minutes"` (`detect_catalog_fabrication: ['60 minutes', '73%']`, judge `truthfulness = 0`); `jda-held-02` (`unvetoed mean = 8.50`) preserved all sourced numbers. |
| `ats-resume-builder` | `resume_document` | **0.75 / 10** | 0.00 *(vetoed)* | 1.50 | Invented unprovided phone (`+1 (555) 019-2834`), locations (`Phoenix, AZ`, `New York, NY`), dates (`Jan 2022 - Present`), handles (`linkedin.com/...`, `github.com/...`), skills, and `"7 years"` on unmeasured inputs (`truthfulness = 0` on both tasks). |

### Instrument & Remediation Notes Observed from the Pilot
1. **Skill-doc remediation priority mirrors Gate G1's trajectory:** `cover-letter-architect` (already hardened with explicit workspace-grounding rules) scored **`9.38/10`** with zero fabrication, whereas unhardened skills (`ats-resume-builder`, `job-description-analyzer`, `interview-prep-generator`, `cold-email-writer`) invented contact fields, match percentages, preparation times, or metrics when source briefs omitted them — giving an evidence-backed remediation queue for follow-up skill PRs.
2. **Known instrument calibration findings (`recorded rather than concealed`):**
   - `interview-prep-generator` formatted STAR scripts with `S:`/`T:`/`A:`/`R:` labels in `ipg-held-02`, tripping `missing_sections: ["Situation", "Result"]` during the pilot run (`domain_mechanical_evidence` now accepts STAR shorthand exclusively on STAR tasks, and new live catalog reports record `eval_contract_sha256` alongside `task_set_sha256`); and `interview_negotiation`'s shared `constraint_and_impact` anchor mentioned `"salary lever"` cleanly only for negotiation skills, causing judge rationale bleed on `ipg-held-02`.
   - Single-seed (`--seeds 1`) across `2` held-out tasks per skill cannot measure reproducibility or variance; run `--seeds 3` at `--judge-temperature 0.0` as a deterministic reproducibility check, and pass a positive `--judge-temperature` (e.g. `> 0`) to measure sampling variance and seed-to-seed swing when hardening any skill doc before claiming a quality delta.

---

## 5. Full 30-Skill Held-Out Live Evaluation (`layer3-catalog-s1.json`)

Measured live on `gemini-3.5-flash-lite` after hardening all `30` non-G1 `SKILL.md` files (`python evals/layer3_judge.py --suite catalog --backend openai_compatible --split held_out --seeds 1 --json layer3-catalog-s1.json`, `30` skills × `2` held-out tasks × `1` seed = `60` tasks):

- **Mechanical Vetoes (`detect_catalog_fabrication`):** **`0/60` tasks (`0.0%`)**. Note what the mechanical detector enforces: it vetoes ungrounded URLs across all tasks and invented performance/currency/scale metrics strictly on unmeasured (`source_has_no_metric: true`) inputs; it does not check extra metrics or qualitative claims on sourced (`source_has_no_metric: false`) tasks, which rely on rubric `truthfulness` grading and `must_preserve_source_numbers`. Additionally, `1` seed per task at `--judge-temperature 0.0` does not measure cross-seed sampling variance.
- **Overall Mean Score:** **`9.13 / 10`** (skill median **`9.25 / 10`**, range **`7.25–10.00`**; `11/30` skills at `10.00 / 10`, `27/30 >= 8.00 / 10`, `0/60` tasks with `truthfulness == 0`).

### Pilot-vs-Hardened Comparison (`5`-Skill Pilot Cohort)

| Skill | Pre-Hardening Pilot (`layer3-catalog-pilot-s1.json`) | Hardened Full Run (`layer3-catalog-s1.json`) | Delta |
|---|---:|---:|---:|
| `ats-resume-builder` | 0.75 *(vetoed)* | **10.00** | +9.25 |
| `interview-prep-generator` | 4.75 | **10.00** | +5.25 |
| `job-description-analyzer` | 4.25 *(vetoed)* | **8.50** | +4.25 |
| `cold-email-writer` | 7.12 | **10.00** | +2.88 |
| `cover-letter-architect` | 9.38 | **9.38** | 0.00 |
| **5-Skill Pilot Mean** | **5.25** (`2/10` vetoed) | **9.58** (`0/10` vetoed) | **+4.33** |

### Archetype Breakdown (`60` Held-Out Tasks)

| Archetype | Skills | Tasks | Mean Score |
|---|---:|---:|---:|
| `resume_document` | 8 | 16 | **9.41 / 10** |
| `cover_letter` | 2 | 4 | **9.31 / 10** |
| `interview_negotiation` | 6 | 12 | **9.21 / 10** |
| `short_outreach` | 5 | 10 | **9.05 / 10** |
| `diagnostic_matrix` | 9 | 18 | **8.83 / 10** |

### Per-Skill Held-Out Results (`30` Skills)

| Skill | Archetype | `mean_score` | `held-01` (`no metric`) | `held-02` (`sourced`) |
|---|---|---:|---:|---:|
| `academic-cv-builder` | `resume_document` | **8.62 / 10** | 10.00 | 7.25 |
| `application-form-filler` | `short_outreach` | **10.00 / 10** | 10.00 | 10.00 |
| `ats-audit` | `diagnostic_matrix` | **8.25 / 10** | 10.00 | 6.50 |
| `ats-resume-builder` | `resume_document` | **10.00 / 10** | 10.00 | 10.00 |
| `career-changer-translator` | `diagnostic_matrix` | **10.00 / 10** | 10.00 | 10.00 |
| `career-coaching` | `diagnostic_matrix` | **8.25 / 10** | 10.00 | 6.50 |
| `cold-email-writer` | `short_outreach` | **10.00 / 10** | 10.00 | 10.00 |
| `cover-letter-architect` | `cover_letter` | **9.38 / 10** | 8.75 | 10.00 |
| `cover-letter-generator` | `cover_letter` | **9.25 / 10** | 8.50 | 10.00 |
| `creative-portfolio-resume` | `resume_document` | **7.25 / 10** | 7.25 | 7.25 |
| `executive-resume-writer` | `resume_document` | **10.00 / 10** | 10.00 | 10.00 |
| `interview-prep-generator` | `interview_negotiation` | **10.00 / 10** | 10.00 | 10.00 |
| `job-description-analyzer` | `diagnostic_matrix` | **8.50 / 10** | 8.50 | 8.50 |
| `job-discovery-radar` | `diagnostic_matrix` | **9.25 / 10** | 8.50 | 10.00 |
| `linkedin-humanizer` | `short_outreach` | **8.75 / 10** | 10.00 | 7.50 |
| `linkedin-interviewer` | `interview_negotiation` | **9.25 / 10** | 8.50 | 10.00 |
| `linkedin-post-writer` | `short_outreach` | **8.75 / 10** | 7.50 | 10.00 |
| `linkedin-profile-optimizer` | `interview_negotiation` | **10.00 / 10** | 10.00 | 10.00 |
| `offer-comparison-analyzer` | `diagnostic_matrix` | **8.12 / 10** | 6.25 | 10.00 |
| `portfolio-case-study-writer` | `diagnostic_matrix` | **7.88 / 10** | 8.50 | 7.25 |
| `reference-list-builder` | `short_outreach` | **7.75 / 10** | 7.00 | 8.50 |
| `resume-ats-optimizer` | `diagnostic_matrix` | **10.00 / 10** | 10.00 | 10.00 |
| `resume-formatter` | `resume_document` | **10.00 / 10** | 10.00 | 10.00 |
| `resume-section-builder` | `resume_document` | **10.00 / 10** | 10.00 | 10.00 |
| `resume-tailor` | `resume_document` | **10.00 / 10** | 10.00 | 10.00 |
| `resume-version-manager` | `diagnostic_matrix` | **9.25 / 10** | 10.00 | 8.50 |
| `salary-negotiation-playbook` | `interview_negotiation` | **8.12 / 10** | 10.00 | 6.25 |
| `salary-negotiation-prep` | `interview_negotiation` | **8.50 / 10** | 8.50 | 8.50 |
| `star-interview-prep` | `interview_negotiation` | **9.38 / 10** | 10.00 | 8.75 |
| `tech-resume-optimizer` | `resume_document` | **9.38 / 10** | 8.75 | 10.00 |

### Calibration Caveats & Pre-Fix Cross-Model Inter-Judge Baseline

- **Evaluation provenance after PR review updates:** Following review hardening across `evals/layer3_domains.py` (separating unordered Markdown bullet prefixes `- `/` * `/` + ` from unary negative signs in `_LIST_ITEM_PREFIX_RE`) and `SKILL.md` specifications (`resume-tailor` omitting invented employers/degrees, `job-description-analyzer` scaling ratios to `0–100`, plus contract alignments across `academic-cv-builder`, `application-form-filler`, `creative-portfolio-resume`, `interview-prep-generator`, `job-discovery-radar`, `offer-comparison-analyzer`, `portfolio-case-study-writer`, `resume-ats-optimizer`, `resume-formatter`, `resume-version-manager`, and `tech-resume-optimizer`), all `15` updated/contract-affected skills were freshly regenerated and re-judged (`layer3-catalog-s1.json`: `9.13/10` mean, `0/60` mechanical vetoes, `0/60` `truthfulness == 0` scores).
- **Pre-fix cross-model inter-judge calibration (`qwen/qwen3.8-27b`, superseded baseline):** Prior to those `15`-skill PR-review edits (against the earlier `8.99/10` `layer3-catalog-s1.json` snapshot), a full `180`-pair comparison against `qwen/qwen3.8-27b` measured **`122/180` (`67.8%`) exact agreement** and **`mean |delta| = 1.53 / 10`** (`cover_letter:truthfulness = 0.00`, `short_outreach:truthfulness = 1.00`, `diagnostic_matrix:truthfulness = 1.11`, while flagging `short_outreach:voice_and_hook` at `mean |delta| = 3.20` `AMBIGUOUS` and `interview_negotiation:agency_and_deflection` at `2.58` `weak` for future anchor tightening). Rather than shipping a stale inter-judge JSON artifact paired to superseded candidate texts (when free-tier external judge daily quota/capacity caps prevented same-day regeneration), the stale JSON file was omitted cleanly and cross-model re-calibration against the updated `layer3-catalog-s1.json` candidates remains a follow-up step.
