# Vaeloom Career Skills

Official enterprise collection of production-grade **Career Intelligence Skills, Benchmarks, and Tooling** for autonomous AI agents. Built for the **Vaeloom Personal Career Intelligence Platform** and fully compliant with the Anthropic and OpenAI Agent Skills specifications (`agentskills.io`).

---

## 📊 Measured Benchmark

Paired **held-out evaluation** (`30` unseen prompts = `10` per skill × `3` seeds = `90` generations per arm on `gemini-3.5-flash-lite`, comparing `--mode skill` vs `--mode baseline`, verified by [`scripts/check_doc_figures.py`](scripts/check_doc_figures.py)):

| Metric | Baseline (`--mode baseline`) | With Skill (`--mode skill`) | Paired Lift / 95% Bootstrap CI |
|---|---:|---:|---:|
| **Overall Paired Score (`0–10`)** | `6.17` | **`7.72`** | **`+1.55`** (`+1.551`, CI `[+0.47, +2.68]`) |
| **Task Fabrication Veto Rate** | `20.0%` (`6/30`) | **`3.3%`** (`1/30`*) | **`-16.7%` pts** (CI `[-30.0%, -3.3%]`) |
| **Per-Generation Fabrication** | `12.2%` (`11/90`) | **`2.2%`** (`2/90`*) | `0/90` genuine fabricated numbers |

\* Both `2/90` remaining `--mode skill` mechanical triggers occurred on `ro-held-01` from the legitimate technical term `"N+1"` under `source_has_no_metric=True` (`0/90` real number fabrications; see [docs/failure-taxonomy.md](docs/failure-taxonomy.md)).

| Calibrated Skill (`n = 10` held-out each) | Baseline Mean | Skill Mean | Paired Delta | 95% Bootstrap CI |
|---|---:|---:|---:|---|
| `resume-quantifier` | `5.17` | **`8.38`** | **`+3.21`** | `[+1.13, +5.38]` (`0/10` vetoed vs `3/10` baseline) |
| `resume-optimization` | `6.53` | **`7.58`** | **`+1.05`** | `[-0.16, +2.77]` (`8.42` unvetoed mean, `n=9`) |
| `resume-bullet-writer` | `6.80` | **`7.19`** | **`+0.39`** | `[-1.08, +2.57]` (`0/10` vetoed vs `1/10` baseline) |

See [`docs/layer3-judging.md`](docs/layer3-judging.md) for methodology and 10-task cross-judge details, [`docs/failure-taxonomy.md`](docs/failure-taxonomy.md) for mechanical vs semantic error bounds, and [`docs/two-tier-skill-contract.md`](docs/two-tier-skill-contract.md) for sibling platform sync contracts.

---

## 🏛️ Repository Architecture (Anthropic & OpenAI Standard)

This repository adheres to the progressive disclosure architecture used by premier agent skill ecosystems (Anthropic & OpenAI):

```
vaeloom-skills/
├── .github/workflows/
│   └── ci.yml                     # Continuous integration running tests and evals
├── evals/
│   ├── eval_cases.json            # Deterministic evaluation test cases & assertions
│   └── run_evals.py               # Evals benchmark test runner with strict scoring
├── tests/
│   ├── test_skills_schema.py      # Frontmatter schema, section, & reference JSON tests
│   └── test_skill_scripts.py      # Unit and regression tests for all helper scripts
├── pyproject.toml                 # Python project configuration (pytest, dependencies)
├── package.json                   # NPM manifest with test, eval, and lint scripts
└── skills/
    ├── <skill-slug>/
    │   ├── SKILL.md               # Primary progressive-disclosure agent instructions
    │   ├── scripts/               # Optional deterministic CLI helpers & validators
    │   ├── references/            # Optional domain JSON schemas & reference ontologies
    │   └── templates/             # Optional production templates (markdown, text)
```

---

## 🎯 Skill Catalog (33 Skills — Full Vaeloom Catalog Parity)

### 🌟 Core Vaeloom Flagship Skills

| Skill | Name | Required Scope | Autonomy | Scripts & References |
| :--- | :--- | :--- | :--- | :--- |
| [`ats-resume-builder`](skills/ats-resume-builder/SKILL.md) | ATS Resume Builder | `system.document.compile` | `approval_required` | `templates/standard_single_column.md` |
| [`career-coaching`](skills/career-coaching/SKILL.md) | Career Coaching & Strategy | `memory.read` | `suggest` | Diagnostic coaching & promotion readiness |
| [`ats-audit`](skills/ats-audit/SKILL.md) | ATS Format & Parseability Audit | `system.document.compile` | `suggest` | `scripts/ats_checker.py`, `references/sovren_parsing_rules.json` |
| [`resume-optimization`](skills/resume-optimization/SKILL.md) | Resume Bullet Optimization | `memory.read` | `suggest` | `scripts/xyz_scorer.py`, `references/action_verbs_taxonomy.json` |
| [`job-discovery-radar`](skills/job-discovery-radar/SKILL.md) | Job Discovery & Market Radar | `system.browser.read` | `autonomous` | `scripts/portal_scanner.py`, `references/ats_endpoints.json` |
| [`cover-letter-architect`](skills/cover-letter-architect/SKILL.md) | Cover Letter Architect | `memory.read` | `suggest` | `templates/three_act_cover_letter.md` |
| [`star-interview-prep`](skills/star-interview-prep/SKILL.md) | STAR Interview Story Prep | `memory.read` | `suggest` | `scripts/star_validator.py`, `references/bar_raiser_rubric.json` |
| [`salary-negotiation-playbook`](skills/salary-negotiation-playbook/SKILL.md) | Salary & Offer Negotiation | `memory.read` | `suggest` | `scripts/comp_calculator.py`, `references/negotiation_scripts.json`, `templates/counter_offer_email.md` |

### 🛠️ Specialized Role, Document & Interview Skills (25 Skills)

| Skill Slug | Description |
| :--- | :--- |
| [`academic-cv-builder`](skills/academic-cv-builder/SKILL.md) | Academic CVs with publications, grants, and teaching tenure. |
| [`application-form-filler`](skills/application-form-filler/SKILL.md) | Context-aware job application field filling from CV and JD. |
| [`career-changer-translator`](skills/career-changer-translator/SKILL.md) | Translate cross-industry competencies and transferable skills. |
| [`cold-email-writer`](skills/cold-email-writer/SKILL.md) | Personalized outreach to hiring managers and technical leads. |
| [`cover-letter-generator`](skills/cover-letter-generator/SKILL.md) | Structured 250–400 word value-driven cover letter generation. |
| [`creative-portfolio-resume`](skills/creative-portfolio-resume/SKILL.md) | Balances aesthetic visual presentation with strict ATS compliance. |
| [`executive-resume-writer`](skills/executive-resume-writer/SKILL.md) | C-suite and VP level leadership resumes emphasizing P&L and scale. |
| [`interview-prep-generator`](skills/interview-prep-generator/SKILL.md) | Question prediction, STAR answer banking, and reverse interview queries. |
| [`job-description-analyzer`](skills/job-description-analyzer/SKILL.md) | Analyze job postings, calculate match scores, identify gaps, and create application strategy. |
| [`linkedin-profile-optimizer`](skills/linkedin-profile-optimizer/SKILL.md) | Headline & profile conversion optimization, 220-char budget linting, and 12-criteria 100-pt audit (`scripts/profile_evaluator.py`, `scripts/headline_lint.py`, `references/rubric.json`). |
| [`linkedin-interviewer`](skills/linkedin-interviewer/SKILL.md) | Diagnostic interview builder compiling verified receipts, turning points, and scars into a Story Bank (`scripts/story_bank_validator.py`, `references/question-bank.md`, `templates/story_bank.md`). |
| [`linkedin-humanizer`](skills/linkedin-humanizer/SKILL.md) | Strips invisible unicode smuggling, normalizes typography, and removes 113 AI tropes while preserving numbers (`scripts/humanize.py`, `scripts/detect.py`, `references/slop.json`). |
| [`linkedin-post-writer`](skills/linkedin-post-writer/SKILL.md) | Drafts viral-ready, high-dwell-time posts using 21 hook formulas and 10 founder angles (`references/hooks.json`, `references/founder-topics.md`). |
| [`offer-comparison-analyzer`](skills/offer-comparison-analyzer/SKILL.md) | Multi-offer side-by-side total compensation and benefits comparison. |
| [`portfolio-case-study-writer`](skills/portfolio-case-study-writer/SKILL.md) | Deep engineering and product case studies with architecture impact. |
| [`reference-list-builder`](skills/reference-list-builder/SKILL.md) | Formatted reference sheets with context briefings for advocates. |
| [`resume-ats-optimizer`](skills/resume-ats-optimizer/SKILL.md) | Comprehensive keyword optimization and ATS parseability linting. |
| [`resume-bullet-writer`](skills/resume-bullet-writer/SKILL.md) | Achievement-focused bullet transformations with active power verbs. |
| [`resume-formatter`](skills/resume-formatter/SKILL.md) | Parser-safe typographic hierarchy and clean single-column layouts. |
| [`resume-quantifier`](skills/resume-quantifier/SKILL.md) | Extracting metrics, estimates, and business impact from plain responsibilities. |
| [`resume-section-builder`](skills/resume-section-builder/SKILL.md) | Target section composition (Projects, Certifications, Leadership). |
| [`resume-tailor`](skills/resume-tailor/SKILL.md) | Truthful JD-to-resume tailoring without fabrication or false credentials. |
| [`resume-version-manager`](skills/resume-version-manager/SKILL.md) | Master resume version tracking and variant management. |
| [`salary-negotiation-prep`](skills/salary-negotiation-prep/SKILL.md) | 75th percentile market compensation benchmarks and negotiation scripts. |
| [`tech-resume-optimizer`](skills/tech-resume-optimizer/SKILL.md) | Software engineering, systems architecture, and engineering management resumes. |

---

## 🧪 Testing & Continuous Evaluation

This repository includes automated testing and evaluation harnesses mirroring production standards:

### 1. Local Setup & Verification Suite
Create a virtual environment, install the package in editable dev mode, and run the offline verification suite:
```bash
python -m venv .venv
# Linux/macOS: source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -e ".[dev]"
python scripts/verify_all.py
```
If installing from a pre-cached wheelhouse offline without build isolation, use `pip install --no-build-isolation --no-deps -e .`. Running `pytest tests/ -v` directly exercises:
- **Schema & Contract Validation**: Frontmatter, YAML format, required sections (`# Title`, `## Mission`, `## Operating Rules`, `## Triggers`, `## Output Contract`), and two-tier catalog contract (`catalog_contract.json`).
- **Placeholder & Reference Integrity**: Unresolved `TODO` / template tag rejection and valid JSON reference parsing.
- **Script Unit Tests**: Every Python helper script exercised against valid and adversarial inputs.

### 2. Evaluation Benchmark Harnesses (`evals/`)
Run Layer 2 deterministic evaluations and Layer 3 synthetic plumbing verification offline:
```bash
python evals/run_evals.py
python evals/layer3_judge.py --backend stub --split held_out --seeds 3
```
> **Note:** `--backend stub` verifies offline harness wiring and split isolation deterministically; it prints a **plumbing report**, not a quality verdict. To run **live** Layer 3 judging or inter-judge calibration, copy [`.env.example`](.env.example) to `.env` with `OPENAI_COMPATIBLE_*` / `SECOND_JUDGE_*` credentials (never committed; process env vars override `.env`, and `VAELOOM_NO_DOTENV=1` disables `.env` lookup for isolated tests).

Layer 2 validates deterministic helper scripts against scenario fixtures:
- `eval-ats-001`: Multi-column and table parsing hazard detection.
- `eval-xyz-001`: Passive verb flagging and metric density scoring.
- `eval-xyz-002`: High-agency metric-driven XYZ bullet point scoring.
- `eval-comp-001`: Accurate multi-component Total Comp modeling (Base + Bonus + Equity + Sign-on).
- `eval-star-001`: Detection of the "We Trap" (passive team deflection) in behavioral interviews.

### 3. Continuous Integration
All PRs and pushes to `master` trigger the GitHub Actions workflow in [`.github/workflows/ci.yml`](.github/workflows/ci.yml).

---

## 📦 Usage & Installation

### With Vaeloom (Optional Platform Integration)
Standalone CLI usage and verification in this repository do not require running [Vaeloom](https://github.com/Driftloom/Vaeloom). When used inside Vaeloom (`apps/api` and `apps/web`), all 33 shared skills can also be dynamically synced via the optional Vaeloom backend endpoint:
```bash
POST /capabilities/sync-github
```
Cross-repo two-tier fidelity against a sibling Vaeloom checkout can be verified with:
```bash
python scripts/check_catalog_fidelity.py --catalog ../Vaeloom/apps/api/src/api/services/skill_catalog_service.py --require-catalog
```

### With Claude Code & Antigravity Agents
Install into your active agent directory:
```bash
cp -r skills/* ~/.agents/skills/
```

---

## Multi-Domain Layer 3 Suite (All 33 Skills)

Beyond the `3` Gate G1 bullet skills in `evals/layer3_tasks.json`, Layer 3 covers all `30` remaining skills (`120` tasks across `5` output archetypes in `evals/layer3_catalog_tasks.json` + `evals/layer3_domains.py`, bringing total Layer 3 task coverage to `180` across `33/33` skills):

- **Full `30`-skill live held-out run (`layer3-catalog-s1.json`, `poolside/laguna-xs-2.1` via NVIDIA NIM, `1` seed × `60` held-out tasks across all current `SKILL.md` hashes):** **`2/60` (`3.3%`) mechanical vetoes** (`forbid_ungrounded_urls` enabled on `10/60` tasks; invented-metric regex targets unmeasured `30/60` tasks) with **`8.72/10` overall mean** (**`9.05/10` skill-weighted unvetoed** / **`9.02/10` task-weighted unvetoed**, median **`9.38/10`**, `14/30` at `10.00/10`, and `7/9` Round-2 updated skills scoring `9.25–10.00/10`; see [`docs/layer3-catalog.md`](docs/layer3-catalog.md) for per-skill scores and defect breakdowns).
- **Cross-model `180`-pair inter-judge verification ([`layer3-catalog-interjudge.json`](layer3-catalog-interjudge.json), `nvidia/nemotron-3.5-bolt-e4b`):** **`105/180` (`58.3%`) exact agreement** (`mean |delta| = 2.44/10`, `0.83–1.25` on `interview_negotiation:truthfulness` / `short_outreach:truthfulness` / `diagnostic_matrix:diagnostic_precision` / `cover_letter:pain_point_alignment`, flagging `resume_document:structural_fidelity` at `4.69` `AMBIGUOUS` for follow-up anchor tightening).

```bash
# Offline synthetic check across all 30 non-G1 skills
python evals/layer3_judge.py --suite catalog --backend stub --split held_out --seeds 3

# Inspect all 33 skills across both suites
python evals/layer3_judge.py --suite all --list
```

See [`docs/layer3-catalog.md`](docs/layer3-catalog.md), [`layer3-catalog-s1.json`](layer3-catalog-s1.json), [`layer3-catalog-interjudge.json`](layer3-catalog-interjudge.json), and [`layer3-catalog-pilot-s1.json`](layer3-catalog-pilot-s1.json) for archetype definitions, deterministic domain checks, and live benchmark results.

---

## 📄 License
MIT
