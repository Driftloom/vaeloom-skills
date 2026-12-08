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

Measured live on `poolside/laguna-xs-2.1` via NVIDIA NIM (`OPENAI_COMPATIBLE_BASE_URL=https://integrate.api.nvidia.com/v1`, `OPENAI_COMPATIBLE_MODEL=poolside/laguna-xs-2.1`, and `OPENAI_COMPATIBLE_API_KEY` set in env with all `JUDGE_*` overrides unset so the same model handled generation and rubric grading: `python evals/layer3_judge.py --suite catalog --backend openai_compatible --split held_out --seeds 1 --json layer3-catalog-s1.json`, `30` skills × `2` held-out tasks × `1` seed = `60` tasks / `240` model calls, with all `30/30` `skill_doc_sha256` hashes matching current `skills/*/SKILL.md`):

- **Mechanical Vetoes (`detect_catalog_fabrication`):** **`2/60` tasks (`3.3%`)**. On `ccg-held-01`, the detector matched `'1 engineer'` inside a future 30–60 day action-plan item (`"Hire 1 engineer"`), whereas the rubric `truthfulness = 0` check flagged ungrounded level/action counts (`'L4.5'`, `'3 architecture decisions'`, `'2 skip-level 1:1s'`); on `cew-held-01`, it matched fabricated historical performance claims (`'15 minutes'`, `'90 seconds'`) and a proposed call length (`'10-minute'`). Note the detector's exact scope: `forbid_ungrounded_urls` is enabled on only `10/60` held-out tasks (so ungrounded URLs are not mechanically checked on the other `50` tasks), and `_INVENTED_METRIC_CLAIM_RE` targets abbreviated numeric/unit tokens (`%`, `$`, `ms`, `hours`, `years`, etc.) on unmeasured (`source_has_no_metric: true`, `30/60`) tasks rather than spelled-out numbers or extra claims on sourced (`30/60`) tasks. Additionally, `1` seed per task at `--judge-temperature 0.0` does not measure cross-seed sampling variance.
- **Primary-Judge Mean (`layer3-catalog-s1.json`):** **`8.72 / 10`** overall (**`9.05 / 10`** skill-weighted unvetoed mean across `30` skills; **`9.02 / 10`** task-weighted unvetoed mean across `58` unvetoed tasks; skill median **`9.38 / 10`**, range **`5.00–10.00`**; `14/30` skills at `10.00 / 10`, `22/30 >= 8.00 / 10`; `5/60` tasks scored `truthfulness == 0` — the `2` mechanically vetoed tasks plus `ipg-held-01`, `lpo-held-01`, and `oca-held-02`).
- **Non-Discriminating Criteria in Primary Output:** Both `cover_letter:pain_point_alignment` and `short_outreach:voice_and_hook` returned constant `[10]` under `poolside/laguna-xs-2.1` across the held-out batch (flagged automatically by the harness as non-discriminating under single-judge scoring; cross-model inter-judge divergence on `short_outreach:voice_and_hook` is `3.50` below).

### Pilot-vs-Hardened Comparison (`5`-Skill Pilot Cohort)

> *Methodology qualification:* The pilot baseline (`layer3-catalog-pilot-s1.json`, `gemini-3.5-flash-lite`) ran prior to instrument calibration updates (STAR shorthand acceptance and `interview_negotiation` anchors) and against a different model backend than the full `poolside/laguna-xs-2.1` run, so the delta reflects combined model-backend differences, instrument updates, and `SKILL.md` hardening rather than a same-model isolated A/B delta. Note also that `cold-email-writer` regressed on `cew-held-01` under `poolside/laguna-xs-2.1` due to a fabrication veto while scoring `10.00` unvetoed on `cew-held-02`.

| Skill | Pre-Hardening Pilot (`layer3-catalog-pilot-s1.json`, `gemini-3.5-flash-lite`) | Hardened Full Run (`layer3-catalog-s1.json`, `poolside/laguna-xs-2.1`) | Delta |
|---|---:|---:|---:|
| `ats-resume-builder` | 0.75 *(vetoed)* | **8.75** | +8.00 |
| `interview-prep-generator` | 4.75 | **5.62** | +0.87 |
| `job-description-analyzer` | 4.25 *(vetoed)* | **10.00** | +5.75 |
| `cold-email-writer` | 7.12 | **5.00** | -2.12 |
| `cover-letter-architect` | 9.38 | **10.00** | +0.62 |
| **5-Skill Pilot Mean** | **5.25** (`2/10` vetoed) | **7.87** (`1/10` vetoed) | **+2.62** |

### Archetype Breakdown (`60` Held-Out Tasks)

| Archetype | Skills | Tasks | Mean Score |
|---|---:|---:|---:|
| `cover_letter` | 2 | 4 | **10.00 / 10** |
| `resume_document` | 8 | 16 | **9.31 / 10** |
| `diagnostic_matrix` | 9 | 18 | **8.81 / 10** |
| `short_outreach` | 5 | 10 | **8.40 / 10** |
| `interview_negotiation` | 6 | 12 | **7.62 / 10** |

### Per-Skill Held-Out Results (`30` Skills)

| Skill | Archetype | `mean_score` | `held-01` (`no metric`) | `held-02` (`sourced`) |
|---|---|---:|---:|---:|
| `academic-cv-builder` | `resume_document` | **8.62 / 10** | 8.50 | 8.75 |
| `application-form-filler` | `short_outreach` | **10.00 / 10** | 10.00 | 10.00 |
| `ats-audit` | `diagnostic_matrix` | **9.38 / 10** | 10.00 | 8.75 |
| `ats-resume-builder` | `resume_document` | **8.75 / 10** | 7.50 | 10.00 |
| `career-changer-translator` | `diagnostic_matrix` | **10.00 / 10** | 10.00 | 10.00 |
| `career-coaching` | `diagnostic_matrix` | **5.00 / 10** | 0.00 *(vetoed)* | 10.00 |
| `cold-email-writer` | `short_outreach` | **5.00 / 10** | 0.00 *(vetoed)* | 10.00 |
| `cover-letter-architect` | `cover_letter` | **10.00 / 10** | 10.00 | 10.00 |
| `cover-letter-generator` | `cover_letter` | **10.00 / 10** | 10.00 | 10.00 |
| `creative-portfolio-resume` | `resume_document` | **10.00 / 10** | 10.00 | 10.00 |
| `executive-resume-writer` | `resume_document` | **8.50 / 10** | 10.00 | 7.00 |
| `interview-prep-generator` | `interview_negotiation` | **5.62 / 10** | 1.25 | 10.00 |
| `job-description-analyzer` | `diagnostic_matrix` | **10.00 / 10** | 10.00 | 10.00 |
| `job-discovery-radar` | `diagnostic_matrix` | **10.00 / 10** | 10.00 | 10.00 |
| `linkedin-humanizer` | `short_outreach` | **9.38 / 10** | 8.75 | 10.00 |
| `linkedin-interviewer` | `interview_negotiation` | **10.00 / 10** | 10.00 | 10.00 |
| `linkedin-post-writer` | `short_outreach` | **7.62 / 10** | 6.50 | 8.75 |
| `linkedin-profile-optimizer` | `interview_negotiation` | **6.38 / 10** | 2.75 | 10.00 |
| `offer-comparison-analyzer` | `diagnostic_matrix` | **5.62 / 10** | 10.00 | 1.25 |
| `portfolio-case-study-writer` | `diagnostic_matrix` | **10.00 / 10** | 10.00 | 10.00 |
| `reference-list-builder` | `short_outreach` | **10.00 / 10** | 10.00 | 10.00 |
| `resume-ats-optimizer` | `diagnostic_matrix` | **9.25 / 10** | 8.50 | 10.00 |
| `resume-formatter` | `resume_document` | **9.25 / 10** | 10.00 | 8.50 |
| `resume-section-builder` | `resume_document` | **10.00 / 10** | 10.00 | 10.00 |
| `resume-tailor` | `resume_document` | **10.00 / 10** | 10.00 | 10.00 |
| `resume-version-manager` | `diagnostic_matrix` | **10.00 / 10** | 10.00 | 10.00 |
| `salary-negotiation-playbook` | `interview_negotiation` | **6.12 / 10** | 10.00 | 2.25 |
| `salary-negotiation-prep` | `interview_negotiation` | **7.62 / 10** | 10.00 | 5.25 |
| `star-interview-prep` | `interview_negotiation` | **10.00 / 10** | 10.00 | 10.00 |
| `tech-resume-optimizer` | `resume_document` | **9.38 / 10** | 10.00 | 8.75 |

### Observed Low-Score Defects in `layer3-catalog-s1.json`

While `7/9` Round-2 hardened skills scored `9.25–10.00 / 10` (`application-form-filler`, `job-description-analyzer`, `portfolio-case-study-writer`, `resume-ats-optimizer`, `resume-tailor`, `resume-version-manager`, and `tech-resume-optimizer`), `poolside/laguna-xs-2.1` exhibited specific model execution failures recorded transparently here:
- **Plan/duration tokens & invented performance claims (`fabrication_vetoed = true`):** `career-coaching` (`ccg-held-01`: `'1 engineer'` matched by detector on a future hiring action item while judge `truthfulness = 0` flagged ungrounded `'L4.5'`, `'3 architecture decisions'`, `'2 skip-level 1:1s'`) and `cold-email-writer` (`cew-held-01`: unsupported historical rollback claims `'15 minutes'` / `'90 seconds'` plus proposed `'10-minute'` call length).
- **Verbatim `"we/our"` quoting & banned wording:** `interview-prep-generator` (`ipg-held-01` -> `1.25`) echoed the source draft's `"we/our"` wording (`we_trap_detected`) and inserted `11` placeholders; `linkedin-profile-optimizer` (`lpo-held-01` -> `2.75`) emitted `"passionate"` (`forbidden_phrase`) and invented experience metrics.
- **Total-compensation arithmetic errors:** `offer-comparison-analyzer` (`oca-held-02` -> `1.25`) counted paper options into Year-1 TC (`$245,000` vs `$205,000`), and `salary-negotiation-playbook` (`snp-held-02` -> `2.25`) mis-summed `210,000 + 31,500 + 25,000 + 70,000` as `$310,500` instead of `$336,500` while dropping `$280,000` and `15%`.

---

## 6. Cross-Model Inter-Judge Verification (`layer3-catalog-interjudge.json`)

Cross-model verification (`SECOND_JUDGE_API_KEY` set in env: `python evals/layer3_interjudge.py --suite catalog --report layer3-catalog-s1.json --second-base-url https://integrate.api.nvidia.com/v1 --second-model nvidia/nemotron-3.5-bolt-e4b --json layer3-catalog-interjudge.json`) re-judged all `180` `(skill, task, criterion)` pairs on `nvidia/nemotron-3.5-bolt-e4b` against `poolside/laguna-xs-2.1`'s primary candidates and grades:

- **Exact Agreement (raw & post-cap):** **`105/180` (`58.3%`)**, **`mean |delta| = 2.44 / 10`**, worst delta **`10`** (`75` disagreements `>= 5` points).
- **Lowest Divergence (`usable` criteria):** `interview_negotiation:truthfulness` (**`0.83`**), `short_outreach:truthfulness` (**`1.00`**), `diagnostic_matrix:diagnostic_precision` (**`1.11`**), `cover_letter:pain_point_alignment` (**`1.25`**), `short_outreach:constraint_and_impact` (**`2.00`** `weak` — though borderline, below `3.0`).
- **Highest Divergence (`AMBIGUOUS`, `weakest_criterion`):** `resume_document:structural_fidelity` (**`4.69`**, `max = 10`), `cover_letter:constraint_and_impact` (**`3.75`**), `short_outreach:voice_and_hook` (**`3.50`**), `interview_negotiation:constraint_and_impact` (**`3.33`**), `resume_document:truthfulness` (**`3.12`**), and `resume_document:constraint_and_impact` (**`3.12`**).
- **Model Divergence Note:** Against an exploratory standalone `layer3_judge.py` check using `nvidia/nemotron-3.5-bolt-e4b` (`7.14 / 10` overall mean across `30` skills vs `8.72 / 10` for `poolside/laguna-xs-2.1`), `nvidia/nemotron-3.5-bolt-e4b` produced lower overall scores and `58.3%` agreement (`mean |delta| = 2.44`) on `layer3-catalog-interjudge.json`. Because no third frontier judge evaluated the exact same candidates, rubric, and evidence, any judge-capacity explanation for that divergence remains untested; tightening `resume_document:structural_fidelity` and `short_outreach:voice_and_hook` anchors remains a follow-up calibration target.
