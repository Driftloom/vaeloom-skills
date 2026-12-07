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
