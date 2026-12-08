# The Two-Tier Skill Contract

Vaeloom ships each career skill at **two different sizes**, for **two different
consumers**. Neither this repository nor the application said so, which is why
the relationship between them drifted unnoticed.

## The tiers

| Tier | Lives in | Size | Consumer |
|------|----------|------|----------|
| **Full reference** | `skills/<slug>/SKILL.md` (this repo) | 500–3,700 tokens | A human, or an agent that reads the file on demand |
| **Condensed directive** | `markdown_doc` in `apps/api/src/api/services/skill_catalog_service.py` | 400–640 tokens | The agent, injected into the system prompt |

## Why the condensation is forced, not cosmetic

`skill_injection` **drops whole skills rather than truncating them**:

```python
if spent + cost > budget:
    # Whole-skill drop. Truncating here would deliver half an Operating
    # Rules list, which reads as an instruction set with rules missing.
```

A directive that does not fit `SKILL_DIRECTIVE_TOKEN_BUDGET` is therefore
excluded from the run entirely. Measured across the catalog:

- `SKILL_CATALOG` in `Vaeloom` currently bundles **33** condensed directives (`100%` parity with the 33 full skills in `vaeloom-skills`)
- `SKILL_DIRECTIVE_TOKEN_BUDGET` is **4,000** (raised from 1,500 on 2026-10-07)
- so a single run's active budget admits a subset of the 33 skills

That is the whole reason the app carries a shorter document. The full reference
cannot be injected as-is: most full documents exceed the entire budget on their own.

## How faithful is the condensation?

Measured vocabulary overlap between each condensed directive and its full
source across all **33** shared skills now spans **`73.4%–93.3%`** (following
domain hardening across all 30 non-G1 skills and zero-fabrication synchronization
in Vaeloom's condensed tier; earlier pre-hardening parity measured a bimodal
`~49–65%` / `~93–99.5%` distribution).

Both condensed authoring styles remain supported: condensed directives are written
for system-prompt injection under the `4,000`-token budget rather than duplicating
every full reference line verbatim. `check_catalog_fidelity.py` uses overlap as a
**smoke test for unrelated text** (threshold `0.40`, well below the observed
minimum `73.4%`), not as a paraphrase-quality grade, and prints the per-skill
figure so real divergence stays visible even when it passes.

## What the checker enforces

For every skill present in both places:

1. the condensed document declares the same `required_scope` as the full one
2. the condensed document keeps **every** trigger phrase the full one declares
3. both declare the canonical sections (Mission / Operating Rules / Triggers /
   Output Contract)
4. the condensed document fits the directive budget
5. the condensed document is derived from the full one

Point 2 is one-directional on purpose. The condensed tier **may** declare extra
activation phrases; it **may not** drop any. A dropped trigger means a real
request activates nothing, which is invisible until someone reports the skill
"not working".

That check has already caught one real defect: `ats-resume-builder` was missing
`build ats resume` and `single column resume` from its condensed tier, so those
phrasings activated no skill at all.

## Full catalog parity is explicit (`0` one-sided skills)

This repo holds **33** skills and the Vaeloom app catalog holds **33**, all **33** shared:

- **0 repo-only** — the `5` previously unbundled skills (`cover-letter-generator`,
  `resume-ats-optimizer`, `resume-formatter`, `resume-section-builder`, and
  `salary-negotiation-prep`) are now bundled in `Vaeloom` (`SKILL_CATALOG`).
- **0 catalog-only** — earlier app-native engineering-tooling entries (`11` skills)
  were removed from `Vaeloom` (`SKILL_CATALOG` holds all `33` career skills).

Both sets are declared in [`catalog_contract.json`](../catalog_contract.json) and
verified against reality (`0 repo_only + 33 shared = 33`). Without a declaration
the checker could only ever be red; with one, an accidental addition or removal
fails the build.

## Running it

```bash
# from this repo, pointing at the application (strict mode recommended)
python scripts/check_catalog_fidelity.py \
  --catalog ../Vaeloom/apps/api/src/api/services/skill_catalog_service.py \
  --require-catalog

# machine-readable
python scripts/check_catalog_fidelity.py --catalog <path> --json report.json
```

When `--catalog` is omitted, `check_catalog_fidelity.py` validates the 33
repository skills and `catalog_contract.json` invariants, marks the cross-repo
catalog comparison explicitly as **`SKIPPED`**, and exits `0` unless `--require-catalog`
is passed or a repository-side check fails.

## What this does not solve

- **Trigger vocabulary coverage.** Token-set matching (see
  `skill_injection._trigger_hits`) means *"tailor my resume"* now activates
  `ats-resume-builder`. But *"I want ATS feedback on my resume formatting"*
  still activates nothing, because `ats-audit` declares `audit resume
  formatting` and the message says *feedback*. Closing that means broadening the
  declared triggers, which is a content decision.
- **Resolved — `5 repo-only` parity gap closed:** All 33 skills in this repo are
  now present in `Vaeloom`'s `SKILL_CATALOG` and seeded web capabilities UI (`33/33`).
- **Resolved — condensed-tier `[X]`/`[Y]` & fabrication drift synced:** All shared
  condensed directives in `../Vaeloom/apps/api/src/api/services/skill_catalog_service.py`
  (including `resume-bullet-writer`, `resume-quantifier`, `resume-optimization`,
  and the 30 non-G1 skills) now enforce zero-fabrication rules without legacy
  `[X]`/`[Y]` slots or `"defensible estimates"` wording.
- **Paraphrase fidelity.** Token-overlap checks verify structural lineage rather
  than grading generation quality; semantic quality across all `33` skills is
  measured directly by Layer 3 (`evals/layer3_judge.py --suite bullet` +
  `--suite catalog`).
