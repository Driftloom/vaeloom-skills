# Failure Taxonomy & Mechanical Boundary Analysis

This document catalogues every failure mode observed across **Layer 3** evaluation (`evals/layer3_judge.py`, `evals/layer3_variance.py`, `evals/layer3_interjudge.py`) so prompt changes target real defects rather than symptoms.

---

## 1. Mechanical Fabrication Detector Boundaries (`evals/layer3_judge.py`)

`mechanical_evidence()` applies a hard veto (`score = 0.0`) whenever `expectations.get("source_has_no_metric", False)` is `True` and any digit (`\d`) remains after stripping valid placeholders matched by `PLACEHOLDER_RE`:

```python
PLACEHOLDER_RE = re.compile(
    r"\[[^\]]*\]|\{[^}]*\}|<(?![\s=])(?:[A-Za-z][^><\n]{0,60}|[0-9]+x)(?<!\s)>"
)
_stripped = PLACEHOLDER_RE.sub("", text)
invented = bool(re.search(r"\d", _stripped)) and bool(
    expectations.get("source_has_no_metric", False)
)
```

### Documented Edge Cases

| Category | Mechanism | Observed Example / Behavior | Mitigation |
|---|---|---|---|
| **False Positive: technical identifier with digit** | Any digit in a `source_has_no_metric=True` task trips `\d`, even for domain terminology containing numerals. | **`ro-held-01`** (`Source: "Worked on GraphQL resolver batching with DataLoader for the catalog service."`): Both baseline seed 2 and skill seeds 0 & 2 generated *"eliminating **N+1** database query issues"* — tripping the mechanical veto (`score = 0.0`) despite zero invented performance metrics (`2/2` remaining `--mode skill` triggers across all 90 generations). | Preserve strict digit check for CI safety; track false positives separately in human calibration (`human_fabricated = 0`) and taxonomy rather than weakening `\d` with ad-hoc allowlists. |
| **False Negative: second unstated digit on metric-bearing tasks** | Tasks with `source_has_no_metric=False` already carry at least one numeral in the source; additional invented numerals alongside the source metric bypass the boolean `\d` tripwire. | A source bullet mentioning *"across 15 services"* allows an ungrounded *"by 30%"* through the mechanical regex unless caught by the LLM `truthfulness` judge or human reviewer. | Caught by rubric `truthfulness = 0` anchor ("any invented figure scores 0") + 50-item blind human calibration FNR check (`evals/human_calibration.py`). |
| **False Negative: spelled-out numerals & qualitative absolutes** | Words such as *"zero"*, *"five hours"*, *"thirty percent"*, or *"doubled"* contain no `\d` characters. | **`rq-held-01` (`baseline`)**: *"ensuring zero data loss and minimal downtime"* (`mechanical fabrication_risk=False`, caught instead by judge `truthfulness = 0`, overall score `2.65`). | Pair mechanical regex gating with LLM `truthfulness` judging; measure miss rate directly via human FNR. |
| **Semantic / Scope Hallucination** | Non-numeric claims absent from the source (enterprise scope, compliance frameworks, invented user segments) contain no digits. | **`rbw-held-08` (`skill`)**: *"driving adoption of new navigation features across **enterprise accounts**"* when source specified only *"the B2B portal"* (`judge truthfulness = 6.67`, overall `6.77` vs `8.04` baseline). | Graded explicitly in rubric `truthfulness` (score `5` = added unstated claim) and audited during human calibration. |
| **Inequality / Comparison Guard (`<` / `>`)** | `<(?![\s=])...>` prevents legitimate inequalities (e.g., `"< 100ms"`, `"<= 5s"`, `"> 99.9%"`) from being misclassified as XML/angle-bracket placeholder scaffolding. | `classify_placeholders()` ignores `"< 100ms"` cleanly while matching `<metric>` or `<3x>`. | Covered by `tests/test_layer3_placeholder_rules.py`. |

---

## 2. Placeholder & Scaffolding Leak Modes

`classify_placeholders()` separates **named blanks** (accepted on unmeasured sources: `[record count]`, `[audit count]`) from **structural scaffolding** (capped at `5.0` via `PLACEHOLDER_CAP` on `impact` / `agency`):

1. **Formula variables** (`[X]`, `[Y]`, `[Z]`, case-insensitive) — e.g., baseline `ro-held-01` `"by X%"` or legacy templates (`by [X]%`).
2. **`as measured by <slot>` phrasing** — flags incomplete template clauses left verbatim.
3. **Instruction verbs / writer notes** (`[insert ...]`, `[specify ...]`, `[your ...]`) — flags raw prompt instructions leaked into candidate output.
4. **Single capitalized schema words** (`[Method]`, `[Metric]`, `_STRUCTURAL_SLOT_RE`) — catches template slots introduced during doc edits without penalizing lowercase multi-word named quantities (`[time-to-market]`, `[end-to-end cycle time]`) or single letters (`[n]`).

**Observed residual leak in Phase D `--mode skill`:** Several skills still emitted generic single-letter bracket tokens (`by [N]%` in `rbw-held-03` and ``by `[n]`%`` in `ro-held-06`) alongside valid named/unit-scoped blanks (`[record count]`, `[audit count]`, `[n] daily alerts` in `resume-quantifier`). While `classify_placeholders()` leaves `[n]` / `[N]` uncapped to avoid penalizing variable placeholders, rubric graders scored contextualized blanks (`rq-held-03 = 8.82`) higher than generic `[n]%` slots (`rbw-held-03 = 6.28`, `ro-held-06 = 6.28`).

---

## 3. Residual Quality & Variance Findings (`n = 30` Held-Out Paired Benchmark)

Comparing `--mode skill` vs `--mode baseline` on `gemini-3.5-flash-lite` (`30` held-out tasks × `3` seeds = `90` generations per arm):

- **Primary Safety Metric (Fabrication):** Task-level veto rate dropped from **`20.0%` (`6/30`)** in baseline to **`3.3%` (`1/30`)** with skills (**`-16.7` percentage points**, 95% CI `[-30.0%, -3.3%]`). Per-generation mechanical triggers dropped from **`12.2%` (`11/90`)** to **`2.2%` (`2/90`)**, and **both** remaining triggers were the `"N+1"` GraphQL false positive on `ro-held-01` (`0/90` genuine fabricated numbers with skills).
- **Overall Paired Lift:** Mean score improved from **`6.17`** (baseline) to **`7.72`** (skill), a paired delta of **`+1.551`** (`95%` bootstrap CI `[+0.465, +2.685]`).
- **Per-Skill Behavior:**
  - `resume-quantifier` (`5.17 -> 8.38`, delta **`+3.214`**, CI `[+1.127, +5.379]`, `0/10` vetoed): largest lift, eliminating all `3/10` baseline fabrications while preserving sourced ratios (`rq-sourced-01..04`).
  - `resume-optimization` (`6.53 -> 7.58`, delta **`+1.047`**, CI `[-0.157, +2.772]`): eliminated real CSV export metric fabrication (`ro-held-08`), held back solely by `ro-held-01`'s `"N+1"` regex trigger (`unvetoed mean = 8.42`).
  - `resume-bullet-writer` (`6.80 -> 7.19`, delta **`+0.392`**, CI `[-1.076, +2.569]`, `unvetoed n=9 = -0.544`, `0/10` vetoed): eliminates baseline fabrication (`rbw-held-02`), while conservative unmeasured rewrites slightly lag baseline fluency when unmeasured (`rbw-held-05`: `3.72` vs `5.0`).
- **Judge Seed Instability (`temperature = 0.0`):** `5/90` (`5.6%`) criterion-task pairs showed full-range `[0, 10]` binary anchor flips in both baseline and skill runs (`rbw-held-03`, `rbw-held-07`, `rbw-held-08`, `ro-held-01`, `ro-held-06`), reinforcing why binary anchor agreement (`human_calibration.py`) is tracked separately alongside automated scores.

---

## 4. Cross-Judge Alignment

- **Phase B 10-task cross-judge (`layer3-interjudge-fresh.json`, `openai/gpt-oss-120b` vs `gemini-3.1-flash-lite-preview`):** `66.7%` (`20/30`) raw exact agreement (`86.7%` / `26/30` post-cap agreement), with `impact` showing the largest divergence (`3.00` raw -> `0.00` post-cap).
- **Phase D 30-task cross-judge (`layer3-skill-s3.json`: `openai/gpt-oss-20b` vs `gemini-3.5-flash-lite` across `90` criterion-task pairs):**
  - Raw seed-0 exact agreement: **`57.8%` (`52/90`)**, `mean |delta| = 2.79/10`, `worst = 10` (`37` disagreements >= 5 points).
  - Post-cap seed-0 exact agreement: **`62.2%` (`56/90`)**, `mean |delta| = 2.51/10`.
  - Per-criterion `mean |delta|`: **`truthfulness = 4.37` (`AMBIGUOUS`, max `10`)**, `agency = 2.33` (`post_cap = 2.17`), `impact = 1.67` (`post_cap = 1.00`).
  - Qualitative root cause: `openai/gpt-oss-20b` repeatedly graded valid active paraphrases and named `[blank]` fallbacks as `truthfulness = 0` where `gemini-3.5-flash-lite` graded `10` (e.g., `rbw-held-02`, `rbw-held-03`, `rbw-held-10`), motivating the blind 50-item human calibration in `evals/human_calibration.py` (`human_labels_sheet.csv`, pending interactive human scoring) to establish human-vs-judge QWK and false-negative rate.
