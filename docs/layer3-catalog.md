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

- **Mechanical Vetoes (`detect_catalog_fabrication`):** **`0/60` tasks (`0.0%`)**. Note the detector's exact scope: `forbid_ungrounded_urls` is enabled on only `10/60` held-out tasks (so ungrounded URLs are not mechanically checked on the other `50` tasks), and `_INVENTED_METRIC_CLAIM_RE` targets abbreviated numeric/unit tokens (`%`, `$`, `ms`, `hours`, `years`, etc.) on unmeasured (`source_has_no_metric: true`, `30/60`) tasks rather than spelled-out numbers like `"20 percent"` or extra claims on sourced (`30/60`) tasks. Grounding beyond those patterns relies on rubric `truthfulness` grading and `must_preserve_source_numbers`; additionally, `1` seed per task at `--judge-temperature 0.0` does not measure cross-seed sampling variance.
- **Raw Primary-Judge Mean (`layer3-catalog-s1.json`, preserved unedited at commit `de9476b`):** **`9.13 / 10`** (skill median **`9.25 / 10`**, range **`7.25–10.00`**; `11/30` skills at raw `10.00 / 10`, `27/30 >= 8.00 / 10`, `0/60` primary-judge `truthfulness == 0`).
- **Audited Adjudicated Mean (`4` judge-missed grounding failures corrected from `truthfulness = 10` -> `0`):** **`8.83 / 10`** (`9/30` skills at adjudicated `10.00 / 10` — see **Adjudication Audit** below). Because `gemini-3.5-flash-lite` exhausted its `500 RPD` free-tier daily quota during follow-up re-evaluation, the raw `de9476b` JSON is preserved unchanged with its original provenance rather than overwriting stored scores, and the `9` Round-2 `SKILL.md` fixes await fresh live re-run after quota reset.

### Pilot-vs-Hardened Comparison (`5`-Skill Pilot Cohort)

> *Methodology & adjudication qualification:* As documented in Section 4, the full run updated STAR shorthand acceptance and `interview_negotiation` anchors alongside skill-doc edits, so the pilot-to-full delta reflects combined instrument calibration and skill-hardening changes rather than an isolated A/B measurement of skill documents alone. Under the human adjudication audit below (`ipg-held-02` `10.0 -> 5.5` -> `interview-prep-generator` mean `7.75`), the 5-skill pilot cohort mean is **`9.13 / 10`** (`+3.88` over `5.25`) rather than the raw judge mean `9.58 / 10`.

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

### Adjudication Audit & Post-Snapshot Skill Fixes (`de9476b`)

Review of raw `layer3-catalog-s1.json` candidates surfaced `4` tasks where `gemini-3.5-flash-lite` awarded `truthfulness = 10` despite ungrounded additions; stored JSON scores remain untouched for provenance while audited adjustments and `SKILL.md` fixes are recorded here:

| Skill / Task | Grounding Defect Observed in `de9476b` Output | Raw Task -> Adj. Task | Raw Skill Mean -> Adj. Mean | Remediation Status |
|---|---|---|---|---|
| `interview-prep-generator` (`ipg-held-02`) | Invented storage-layer constraints, latency regressions, and in-memory caching inside counter-probe answer templates | `10.00 -> 5.50` | `10.00 -> 7.75` | Hardened `SKILL.md` rule; pending live re-run |
| `portfolio-case-study-writer` (`pcs-held-01`) | Invented central schema registry, GitHub Actions, PR bots, manual backfills, and `"eliminated ... corruption entirely"` | `8.50 -> 4.00` | `7.88 -> 5.62` | Hardened `SKILL.md` rule; pending live re-run |
| `resume-ats-optimizer` (`rao-held-01`) | Invented placeholder `riley.kapoor@email.com \| 555-019-2834 \| github.com/rileykapoor` and unverified `B.S. in Computer Science` | `10.00 -> 5.50` | `10.00 -> 7.75` | Hardened `SKILL.md` rule; pending live re-run |
| `resume-version-manager` (`rvm-held-02`) | Converted requested variants into active branches and inferred `2024` years for partial `"Oct 20"` / `"Oct 28"` dates | `8.50 -> 4.00` | `9.25 -> 7.00` | Hardened `SKILL.md` rule; pending live re-run |

*(Additional post-`de9476b` Round-2 `SKILL.md` clarifications applied without a live re-run due to `500 RPD` free-tier exhaustion: `application-form-filler`, `job-description-analyzer`, `offer-comparison-analyzer`, `resume-tailor`, and `tech-resume-optimizer`.)*

### Calibration Caveats & Pre-Fix Cross-Model Inter-Judge Baseline

- **Evaluation provenance after PR review updates:** Round-1 review hardening modified `evals/layer3_domains.py` (stripping unordered Markdown bullet prefixes `- `/` * `/` + ` before extracting source numbers in `_LIST_ITEM_PREFIX_RE`) and `15` skills, all freshly regenerated into `layer3-catalog-s1.json` (`de9476b`: raw `9.13/10`, audited `8.83/10`, `0/60` mechanical vetoes). Round-2 `SKILL.md` updates applied afterward await a follow-up live run once Google AI Studio's `500 RPD` quota resets.
- **Pre-fix cross-model inter-judge calibration (`qwen/qwen3.8-27b`, superseded baseline):** Prior to the `15`-skill Round-1 edits (against the earlier `8.99/10` snapshot), a full `180`-pair comparison against `qwen/qwen3.8-27b` measured **`122/180` (`67.8%`) exact agreement** and **`mean |delta| = 1.53 / 10`** (`cover_letter:truthfulness = 0.00`, `short_outreach:truthfulness = 1.00`, `diagnostic_matrix:truthfulness = 1.11`, while flagging `short_outreach:voice_and_hook` at `mean |delta| = 3.20` `AMBIGUOUS` and `interview_negotiation:agency_and_deflection` at `2.58` `weak` for future anchor tightening). Rather than shipping a stale inter-judge JSON artifact paired to superseded candidate texts (when free-tier external judge daily quota/capacity caps prevented same-day regeneration), the stale JSON file was omitted cleanly and cross-model re-calibration against regenerated outputs remains a follow-up step.
