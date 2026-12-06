#!/usr/bin/env python3
"""Is a Layer 3 score real, or is it judge noise?

A single judged number is not a result. This answers three questions about a
saved report, and refuses to answer them any other way:

1. **Signal or noise?** Is the gap between two skills larger than the
   seed-to-seed swing of either skill's mean? The comparison that matters is
   gap-vs-mean-swing. Comparing it against per-task criterion spread (0-10) is
   the wrong denominator and will always declare a difference unresolvable.

2. **How self-consistent is the judge?** Mean standard deviation hides
   catastrophic disagreement: a judge that returns 0, 5 and 10 on three seeds
   has a large sd, but a judge that returns 10, 10 and 10 on one task and
   0, 10, 0 on another does not. Full-range pairs are counted separately,
   because those are the judgements that cannot be trusted at all.

3. **How often does the skill actually fabricate?** The task-level veto is a
   worst-case rule -- one fabricating generation out of three zeroes the task --
   which is correct for fabrication but is not the expected fabrication rate.
   Both are reported so they cannot be confused.

Two refusals guard the arithmetic, at report level and at task-set level: a
report whose skills are not all scored by the same model is refused rather than
averaged into a `between_skill_gap` that belongs to neither.

Usage:
    python evals/layer3_variance.py layer3-live-s3.json
    python evals/layer3_variance.py report.json --compare other.json
"""
from __future__ import annotations

import argparse
import json
import random
import statistics as st
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
from evals.env_config import configure_utf8_stdio  # noqa: E402

# Criteria that carry weight. Disabled ones are excluded from every mean.
WEIGHTED_KEYS = ("truthfulness", "agency", "impact")


def weighted_criteria(result: dict) -> list[str]:
    keys = set()
    for task in result["tasks"]:
        for key, crit in task["criteria"].items():
            if crit.get("weight", 0) > 0:
                keys.add(key)
    return sorted(keys)


def _cap_helpers():
    """The harness's own cap functions, imported rather than reimplemented.

    A local copy of the cap rule here is precisely the drift this module exists
    to catch: the analyser would go on reporting numbers the harness never
    emitted, and the gate would certify a disagreement it had created.

    Two import forms because there are two ways in, and a single one does not
    cover both: imported as part of the `evals` package the module is
    `evals.layer3_judge`, and run as a script (`python evals/layer3_variance.py`)
    the repo root is not on sys.path at all, so only the flat name resolves.
    The package form is tried first so a test process shares one module object
    with the rest of the suite rather than growing a third copy.
    """
    try:
        from evals.layer3_judge import (
            apply_placeholder_cap, classify_placeholders, worst_case_placeholders,
        )
    except ImportError:
        from layer3_judge import (
            apply_placeholder_cap, classify_placeholders, worst_case_placeholders,
        )
    return apply_placeholder_cap, classify_placeholders, worst_case_placeholders


class CapsNotReproducible(RuntimeError):
    """A report claims to be capped and the analyser cannot reproduce the cap.

    Raised instead of a number. Emitting an uncapped score for a capped report
    is worse than refusing: the same report's own `mean_capped` would say 5.0
    while this module said 10.0, and the disagreement is invisible in the
    output because both look like ordinary scores.
    """


def report_is_capped(result: dict) -> bool:
    """Whether a harness with the placeholder caps produced these scores.

    Any criterion anywhere carrying `mean_capped` marks the whole result as
    capped. That is deliberately `any` and not `all`: a report that is halfway
    through migration has some criteria capped and some not, and reading it as
    uncapped would score the already-capped ones from their raw means -- the
    uncapped number this module exists to refuse. Reading it as capped applies
    the cap everywhere, and a criterion no cap ever touched passes through
    unchanged. A report predating the caps carries the field nowhere, so
    `any` over it is false and it is analysed uncapped, which is correct: for
    those reports `mean` is what the total was computed from.

    The trade is the price of `any` -- a result with a single stray
    `mean_capped` is treated as capped throughout. That is the direction that
    degrades into a refusal (`CapsNotReproducible`) rather than into a wrong
    number, which is the only direction worth being wrong in.
    """
    return any(
        "mean_capped" in crit
        for task in result["tasks"]
        for crit in task["criteria"].values()
    )


def task_placeholders_by_seed(task: dict) -> dict:
    """The harness's own per-seed placeholder classification, from the report.

    A report stores each seed's generated text but not its classification, so it
    is recomputed with the harness's own classifier over that text. The result is
    identical to what the harness computed, because classify_placeholders is a
    pure function of the text and reads none of the task's expectations.

    A task carrying no candidates yields nothing, which worst_case_placeholders
    then reads as "no placeholders" -- so a minimal fixture is simply uncapped
    rather than an error.
    """
    _, classify_placeholders, _ = _cap_helpers()
    out = {}
    for seed, text in (task.get("candidates") or {}).items():
        try:
            out[int(seed)] = classify_placeholders(text)
        except (TypeError, ValueError):
            continue
    return out


def _refuse_mixed_recording(result: dict) -> None:
    """Refuse a task set where only some tasks carry `score_by_seed`.

    The decision of read-or-recompute is per task, so a set containing both
    kinds of task would be scored partly by the harness's capped-mean model and
    partly by the per-sample model here, and the mean of the two is neither
    model's number. That is the same drift this module exists to catch, reached
    through a malformed report rather than a second implementation of the rule,
    and it is silent: every task's score looks like an ordinary score and the
    average of two different models looks like an ordinary average.

    This is defensive. The harness writes the field on every task of a report
    or on none, so no report it produces can get here. It exists so that a
    report edited, merged or truncated into that shape is refused rather than
    quietly analysed as a blend.

    Checked once for the whole task set rather than per task, because the
    answer is a property of the set and every task needs the same answer. An
    empty set is not mixed, and is left to the empty-set path in `seed_scores`.
    """
    tasks = result["tasks"]
    recorded = [t for t in tasks if t.get("score_by_seed") is not None]
    if not recorded or len(recorded) == len(tasks):
        return
    raise CapsNotReproducible(
        f"{len(recorded)} of {len(tasks)} tasks in skill {result.get('skill')!r} "
        "record score_by_seed and the rest do not. A task set read partly from "
        "the harness and partly recomputed here blends the harness's "
        "capped-mean model with the per-sample model, and the mean of the two "
        "belongs to neither. Re-run the harness so the report is written whole."
    )


def _recording_state(result: dict) -> str:
    """`recorded`, `unrecorded` or `mixed` for one skill's task set.

    `mixed` is returned rather than resolved here: `_refuse_mixed_recording`
    already names the offending tasks, which is a better message than anything
    the report-level check could produce, so a mixed skill is left to it.
    """
    tasks = result.get("tasks") or []
    recorded = sum(1 for t in tasks if t.get("score_by_seed") is not None)
    if not recorded:
        return "unrecorded"
    return "recorded" if recorded == len(tasks) else "mixed"


def _refuse_cross_skill_mix(report: dict) -> None:
    """Refuse a report where one skill is recorded and another is recomputed.

    `_refuse_mixed_recording` settles this inside a single skill. The same
    malformation one level up blends two skills' means into
    `between_skill_gap`, which is the number the signal-versus-noise verdict is
    read from: a gap whose two sides came from different scoring models belongs
    to neither, and the ratio computed from it looks like an ordinary ratio.

    Each skill passes its own per-skill check first, so this malformation is
    precisely the one that survives both -- it is only visible once the skills
    are compared with each other. That is the same shape as the defect this
    whole branch exists to repair: two places each individually correct, whose
    composition is a wrong answer nobody computed.

    Defensive, like its per-skill counterpart: `evaluate_skill` writes
    `score_by_seed` on every task of a result, so a report it produced cannot
    reach here. It exists so a report edited, merged or trimmed into that shape
    is refused rather than analysed as a blend.

    A skill that is itself mixed is ignored by the tally and left to
    `_refuse_mixed_recording`, which can name the tasks. An all-mixed or
    single-skill report therefore takes the more specific message.
    """
    states = {
        r.get("skill"): _recording_state(r)
        for r in (report.get("results") or [])
    }
    settled = set(states.values()) - {"mixed"}
    if len(settled) < 2:
        return
    recorded = sorted(s for s, v in states.items() if v == "recorded")
    unrecorded = sorted(s for s, v in states.items() if v == "unrecorded")
    raise CapsNotReproducible(
        f"{len(recorded)} of {len(states)} skills in this report record "
        f"score_by_seed ({', '.join(recorded)}) and {len(unrecorded)} do not "
        f"({', '.join(unrecorded)}). Each skill passes its own check, but the "
        "gap between them would then compare the harness's capped-mean model "
        "against the per-sample model, and that gap belongs to neither. "
        "Record the field on every skill or on none; if the report is a "
        "deliberately trimmed subset, drop it from those skills too so the "
        "analyser recomputes all of them by one rule."
    )


def _task_score_at_seed(task: dict, i: int, keys: list[str], capped_report: bool) -> float:
    """One task's score at seed `i`, preferring the number the harness recorded.

    Three cases, in the order they are trusted:

    1. The harness recorded `score_by_seed`. Read it. This is the whole point:
       the harness ran this model, so its number is the harness's number and
       not a reconstruction that has to be kept in step with the harness by
       hand.
    2. No such field, on a task set where no task has it -- a report predating
       it, or one trimmed down to its criteria. Recomputed here from the
       stored samples, capped only if the report says it is capped. This is
       the same shape as the `mean_capped` fallback in `analyse`: the field is
       the fast path, the recomputation is the compatibility path, and both
       read `mean_capped` to decide. A task set where *some* tasks have the
       field is refused by `_refuse_mixed_recording` before this runs, so
       choosing per task here cannot blend the two.
    3. A capped report whose task also carries no per-seed text. The cap cannot
       be reproduced from anything, and the uncapped number this would produce
       contradicts the report's own `mean_capped`. Refuse.

    The fabrication veto is applied last on every path, including the
    recomputation, so a vetoed task reads 0.0 whatever the cap produced.
    """
    recorded = task.get("score_by_seed")
    if recorded is not None:
        if i >= len(recorded):
            raise CapsNotReproducible(
                f"task {task.get('id')!r} records {len(recorded)} per-seed scores "
                f"but seed {i} was requested; the report is inconsistent with the "
                "seed count it is being analysed at"
            )
        return recorded[i]

    if not capped_report:
        return 0.0 if task["fabrication_vetoed"] else sum(
            task["criteria"][k]["samples"][i] * task["criteria"][k]["weight"]
            for k in keys
        )

    if not (task.get("candidates") or {}):
        raise CapsNotReproducible(
            f"task {task.get('id')!r} is part of a capped report but records "
            "neither score_by_seed nor the per-seed text the cap is derived "
            "from. Analysing it uncapped would contradict its own mean_capped."
        )

    apply_placeholder_cap, _, worst_case_placeholders = _cap_helpers()
    worst = worst_case_placeholders({
        s: {"placeholders": p}
        for s, p in task_placeholders_by_seed(task).items()
    })
    score = sum(
        apply_placeholder_cap(k, task["criteria"][k]["samples"][i], worst)
        * task["criteria"][k]["weight"]
        for k in keys
    )
    return 0.0 if task["fabrication_vetoed"] else score


def seed_scores(result: dict, seeds: int) -> list[float]:
    """The skill's mean score computed one seed at a time.

    Reads the harness's own `score_by_seed` wherever the report carries it. The
    classification used to be recomputed here from the stored candidate text,
    which meant the analyser reached its signal-versus-noise verdict through a
    scoring model the harness never ran -- the harness caps a criterion's
    aggregated mean, this capped each sample. Both are defensible alone, and
    the disagreement between them is the one shape of drift this module exists
    to catch, so the number is taken rather than reconstructed.

    Recomputation survives only for reports predating the field, and is the
    same shape as the `mean_capped` fallback in `analyse`. Which of the two a
    task takes is decided per task, so the whole task set is checked for a mix
    first: a set where some tasks record the field and some do not raises
    `CapsNotReproducible` rather than averaging the harness's model with this
    module's. A capped report whose task offers nothing to recompute from
    raises the same way, rather than reporting an uncapped score.

    The veto still wins: a fabricating task reads 0.0 whatever the cap
    produced, because one fabricating generation out of three is meant to zero
    the task.
    """
    _refuse_mixed_recording(result)
    keys = weighted_criteria(result)
    capped_report = report_is_capped(result)
    out = []
    for i in range(seeds):
        per_task = [
            _task_score_at_seed(task, i, keys, capped_report)
            for task in result["tasks"]
        ]
        out.append(st.mean(per_task) if per_task else 0.0)
    return out


def analyse(report: dict) -> dict:
    seeds = report["results"][0]["seeds"]
    _refuse_cross_skill_mix(report)
    per_skill = {r["skill"]: seed_scores(r, seeds) for r in report["results"]}

    pairs = 0
    full_range = []
    sds = []
    for r in report["results"]:
        for t in r["tasks"]:
            for key, crit in t["criteria"].items():
                if crit.get("weight", 0) <= 0:
                    continue
                pairs += 1
                samples = crit["samples"]
                sds.append(crit["stdev"])
                if max(samples) - min(samples) >= 10:
                    full_range.append((r["skill"], t["id"], key, samples))

    gens = 0
    fab_gens = 0
    inferred = 0
    vetoed = 0
    tasks = 0
    # Split by whether the mechanical veto fired. A veto pins a task to 0
    # regardless of how it scored, so a single mean conflates "writes badly"
    # with "invents figures". Those need different fixes, so both are reported.
    unvetoed_means: dict[str, float] = {}
    unvetoed_counts: dict[str, int] = {}
    fabrication_gap: dict[str, float] = {}
    for r in report["results"]:
        # Prefer the recorded task score; older or minimal fixtures may only
        # carry the weighted criteria, so fall back to those rather than
        # requiring a field every report shape has to have.
        #
        # The fallback must read mean_capped, not mean. Since the placeholder
        # caps landed, the harness computes a task total from the capped values,
        # so a fallback built on mean would silently report an uncapped number
        # for exactly the fixtures that lack a recorded score. Reports written
        # before the caps have no mean_capped, and for those mean IS the value
        # the total was computed from, so it remains the correct fallback.
        def task_score(t):
            if "score" in t:
                return t["score"]
            return sum(
                c.get("mean_capped", c["mean"]) * c["weight"]
                for c in t["criteria"].values() if c["weight"] > 0
            )

        clean = [task_score(t) for t in r["tasks"] if not t["fabrication_vetoed"]]
        unvetoed_counts[r["skill"]] = len(clean)
        unvetoed_means[r["skill"]] = round(st.mean(clean), 2) if clean else None
        if clean:
            fabrication_gap[r["skill"]] = round(r["mean_score"] - st.mean(clean), 2)
        for t in r["tasks"]:
            tasks += 1
            vetoed += 1 if t["fabrication_vetoed"] else 0
            # Per-generation fabrication is the mechanical per-seed flag.
            # It was previously inferred from a truthfulness score of 0, which
            # silently counted "wrote untruthfully" as "invented a number" and
            # reported 50% where the real figure was different.
            flags = t.get("fabrication_by_seed")
            if flags is None:
                # Report predates the per-seed field. Say so rather than guess.
                inferred += len(t["criteria"].get("truthfulness", {}).get("samples", []))
                continue
            for flag in flags.values():
                gens += 1
                if flag:
                    fab_gens += 1

    swings = {k: (max(v) - min(v)) for k, v in per_skill.items()}
    means = {k: st.mean(v) for k, v in per_skill.items()}
    if len(means) == 2:
        gap = abs(list(means.values())[0] - list(means.values())[1])
    else:
        gap = max(means.values()) - min(means.values()) if means else 0.0
    max_swing = max(swings.values()) if swings else 0.0

    # On the live run the overall means said "these skills write badly" while the
    # unvetoed means said "these skills write well and invent numbers". If the
    # gap is material the headline mean is measuring fabrication, not prose.
    material_gaps = {
        k: v for k, v in fabrication_gap.items() if abs(v) >= 1.0
    }
    headline_is_fabrication = bool(material_gaps)

    return {
        "backend": report.get("backend"),
        "synthetic": report.get("synthetic"),
        "judge_temperature": report.get("judge_temperature"),
        "seeds": seeds,
        "unvetoed_means": unvetoed_means,
        "unvetoed_task_counts": unvetoed_counts,
        "overall_minus_unvetoed": fabrication_gap,
        "material_fabrication_gaps": material_gaps,
        # If True, quoting mean_score alone misattributes a fabrication defect
        # to prose quality.
        "headline_mean_misattributes_fabrication": headline_is_fabrication,
        "per_skill_seed_means": per_skill,
        "skill_means": means,
        "seed_swing": swings,
        "between_skill_gap": round(gap, 2),
        "max_mean_swing": round(max_swing, 2),
        "gap_over_swing": round(gap / max_swing, 2) if max_swing else None,
        # Zero seed swing means the judge was perfectly repeatable, which is the
        # strongest possible signal. Guarding this on `max_swing` being truthy
        # would invert the answer and report steady judges as unsupported.
        "ordering_supported": bool(gap > max_swing),
        "criterion_task_pairs": pairs,
        "full_range_disagreements": len(full_range),
        "full_range_detail": [
            {"skill": s, "task": t, "criterion": k, "samples": v}
            for s, t, k, v in full_range
        ],
        "full_range_rate": round(100 * len(full_range) / pairs, 1) if pairs else 0.0,
        "mean_criterion_stdev": round(st.mean(sds), 2) if sds else 0.0,
        "generations": gens,
        "fabricating_generations": fab_gens,
        "fabrication_rate_per_generation": round(100 * fab_gens / gens, 1) if gens else None,
        # Non-zero when the report predates the per-seed field, so the rate is
        # genuinely unavailable rather than silently approximated.
        "fabrication_inferred_from_truthfulness": inferred,
        "tasks": tasks,
        "vetoed_tasks": vetoed,
        "veto_rate_worst_case": round(100 * vetoed / tasks, 1) if tasks else 0.0,
    }


def render(a: dict, b: dict | None = None) -> None:
    print("=" * 72)
    print("  LAYER 3 VARIANCE ANALYSIS")
    print("=" * 72)
    print(f"backend {a['backend']}   synthetic={a['synthetic']}   seeds={a['seeds']}")

    print("\n--- skill means and seed swing ---")
    for skill, means in a["per_skill_seed_means"].items():
        swing = a["seed_swing"][skill]
        print(f"  {skill:<26}{[round(m, 2) for m in means]}"
              f"  mean={a['skill_means'][skill]:.2f}  swing={swing:.2f}")

    print("\n--- is the difference real? ---")
    print(f"  between-skill gap                    : {a['between_skill_gap']}")
    print(f"  largest seed-to-seed swing of a mean : {a['max_mean_swing']}")
    if a["max_mean_swing"] == 0:
        print("  the judge was perfectly repeatable across seeds")
    elif a["gap_over_swing"] is not None:
        print(f"  ratio                                : {a['gap_over_swing']}x")
    print(f"  ordering supported                   : {a['ordering_supported']}")
    if not a["ordering_supported"]:
        print("  => the gap does not exceed the noise. Do not report a ranking.")

    print("\n--- judge self-consistency ---")
    print(f"  criterion-task pairs                 : {a['criterion_task_pairs']}")
    print(f"  mean criterion stdev                 : {a['mean_criterion_stdev']}")
    print(f"  full-range (0 vs 10) disagreements   : {a['full_range_disagreements']}"
          f"  ({a['full_range_rate']}%)")
    for d in a["full_range_detail"]:
        print(f"    {d['skill']:<22}{d['task']:<15}{d['criterion']:<14}{d['samples']}")
    print("  These judgements carry no information and should not be averaged.")

    print("\n--- fabrication ---")
    if a["fabrication_inferred_from_truthfulness"]:
        print("  UNMEASURABLE: this report predates the per-seed fabrication flag, so a")
        print(f"  per-generation rate cannot be computed ({a['fabrication_inferred_from_truthfulness']}"
              " generations lack it). Re-run the harness; the task-level figure")
        print("  below is a worst-case rate, not a frequency.")
    else:
        print(f"  per generation (mechanical)           : "
              f"{a['fabricating_generations']}/{a['generations']} = "
              f"{a['fabrication_rate_per_generation']}%")
    print(f"  task level (worst-case veto rule)    : {a['vetoed_tasks']}"
          f"/{a['tasks']} = {a['veto_rate_worst_case']}%")
    print("  The task figure is a worst-case rate: one fabricating generation out")
    print("  of three zeroes the task. Right rule for fabrication, wrong as a")
    print("  frequency. Quote the per-generation number.")

    print("\n--- writing quality vs fabrication (they are different defects) ---")
    print(f"  {'skill':<24}{'overall':>9}{'unvetoed':>10}{'n':>4}   delta")
    for skill in a["skill_means"]:
        u = a["unvetoed_means"].get(skill)
        n = a["unvetoed_task_counts"].get(skill, 0)
        if u is None:
            print(f"  {skill:<24}{a['skill_means'][skill]:>9.2f}{'n/a':>10}{n:>4}"
                  f"   every task vetoed")
            continue
        print(f"  {skill:<24}{a['skill_means'][skill]:>9.2f}{u:>10.2f}{n:>4}"
              f"   {a['overall_minus_unvetoed'][skill]:+.2f}")
    print("  overall counts vetoed tasks as zeros; unvetoed drops them.")
    if a["headline_mean_misattributes_fabrication"]:
        print("\n  MATERIAL GAP: for "
              + ", ".join(sorted(a["material_fabrication_gaps"]))
              + " the overall mean understates the prose by >=1.0 point.")
        print("  These skills do not write badly; they invent figures. Quoting the")
        print("  headline mean would point the fix at the wrong defect.")
    else:
        print("\n  No material gap: overall and unvetoed agree, so the headline mean")
        print("  is not being driven by the veto.")

    if b:
        print("\n--- sample-size sensitivity ---")
        for skill in a["skill_means"]:
            other = b["skill_means"].get(skill)
            if other is None:
                continue
            print(f"  {skill:<26} other={other:>5.2f}   this={a['skill_means'][skill]:>5.2f}"
                  f"   shift={a['skill_means'][skill] - other:+.2f}")
        oa = sum(a["skill_means"].values()) / len(a["skill_means"])
        ob = sum(b["skill_means"].values()) / len(b["skill_means"])
        print(f"  {'OVERALL':<26} other={ob:>5.2f}   this={oa:>5.2f}   shift={oa - ob:+.2f}")

    print("=" * 72)


class PairedComparisonError(ValueError):
    """Raised when baseline and skill reports cannot be cleanly paired."""


def _pair_key_map(report: dict, label: str) -> dict[tuple[str, str], dict]:
    mapping: dict[tuple[str, str], dict] = {}
    for res in report.get("results") or []:
        skill = res.get("skill")
        for task in res.get("tasks") or []:
            tid = task.get("id")
            key = (str(skill), str(tid))
            if key in mapping:
                raise PairedComparisonError(
                    f"{label} contains duplicate task entry for {key}."
                )
            mapping[key] = {
                "skill": skill,
                "split": res.get("split"),
                "seeds": res.get("seeds"),
                "task": task,
            }
    return mapping


def _bootstrap_ci(values: list[float], *, n_boot: int, ci: float, rng: random.Random) -> list[float] | None:
    if not values:
        return None
    if len(values) == 1:
        v = round(values[0], 4)
        return [v, v]
    n = len(values)
    means = [
        st.mean(values[rng.randrange(n)] for _ in range(n))
        for _ in range(n_boot)
    ]
    means.sort()
    alpha = (1.0 - ci) / 2.0
    lo_idx = min(n_boot - 1, max(0, int(alpha * n_boot)))
    hi_idx = min(n_boot - 1, max(0, int((1.0 - alpha) * n_boot) - 1))
    return [round(means[lo_idx], 4), round(means[hi_idx], 4)]


def _paired_subset_metrics(
    paired_items: list[tuple[str, dict, dict]],
    *,
    n_boot: int,
    ci: float,
    seed: int,
) -> dict:
    rng = random.Random(seed)
    n = len(paired_items)
    all_diffs = [float(sk["score"]) - float(bl["score"]) for _, sk, bl in paired_items]
    fab_task_diffs = [
        (100.0 if sk.get("fabrication_vetoed") else 0.0)
        - (100.0 if bl.get("fabrication_vetoed") else 0.0)
        for _, sk, bl in paired_items
    ]

    # Jointly unvetoed mask per task index so marginal bootstrap replicates
    # resample over all N paired tasks and filter inside each replicate.
    joint_flags = [
        (not sk.get("fabrication_vetoed")) and (not bl.get("fabrication_vetoed"))
        for _, sk, bl in paired_items
    ]
    joint_vals = [d for d, ok in zip(all_diffs, joint_flags) if ok]

    # Per-generation fabrication proportions per task.
    sk_gen_fab = 0
    sk_gen_tot = 0
    bl_gen_fab = 0
    bl_gen_tot = 0
    task_gen_diffs: list[float] = []
    for _, sk, bl in paired_items:
        sk_flags = list((sk.get("fabrication_by_seed") or {}).values())
        bl_flags = list((bl.get("fabrication_by_seed") or {}).values())
        sf = sum(1 for v in sk_flags if v)
        bf = sum(1 for v in bl_flags if v)
        sk_gen_fab += sf
        sk_gen_tot += len(sk_flags)
        bl_gen_fab += bf
        bl_gen_tot += len(bl_flags)
        sr = (100.0 * sf / len(sk_flags)) if sk_flags else (100.0 if sk.get("fabrication_vetoed") else 0.0)
        br = (100.0 * bf / len(bl_flags)) if bl_flags else (100.0 if bl.get("fabrication_vetoed") else 0.0)
        task_gen_diffs.append(sr - br)

    all_ci = _bootstrap_ci(all_diffs, n_boot=n_boot, ci=ci, rng=rng)
    fab_ci = _bootstrap_ci(fab_task_diffs, n_boot=n_boot, ci=ci, rng=rng)
    gen_fab_ci = _bootstrap_ci(task_gen_diffs, n_boot=n_boot, ci=ci, rng=rng)

    joint_ci: list[float] | None
    if not joint_vals:
        joint_ci = None
    elif len(joint_vals) == 1:
        v = round(joint_vals[0], 4)
        joint_ci = [v, v]
    else:
        boot_joint: list[float] = []
        for _ in range(n_boot):
            draw = [rng.randrange(n) for _ in range(n)]
            sub = [all_diffs[idx] for idx in draw if joint_flags[idx]]
            if sub:
                boot_joint.append(st.mean(sub))
        if not boot_joint:
            joint_ci = None
        else:
            boot_joint.sort()
            alpha = (1.0 - ci) / 2.0
            lo_idx = min(len(boot_joint) - 1, max(0, int(alpha * len(boot_joint))))
            hi_idx = min(len(boot_joint) - 1, max(0, int((1.0 - alpha) * len(boot_joint)) - 1))
            joint_ci = [round(boot_joint[lo_idx], 4), round(boot_joint[hi_idx], 4)]

    sk_scores = [float(sk["score"]) for _, sk, _ in paired_items]
    bl_scores = [float(bl["score"]) for _, _, bl in paired_items]
    sk_veto = 100.0 * sum(1 for _, sk, _ in paired_items if sk.get("fabrication_vetoed")) / n
    bl_veto = 100.0 * sum(1 for _, _, bl in paired_items if bl.get("fabrication_vetoed")) / n

    return {
        "n_tasks": n,
        "skill_mean": round(st.mean(sk_scores), 4),
        "baseline_mean": round(st.mean(bl_scores), 4),
        "all_tasks": {
            "mean_delta": round(st.mean(all_diffs), 4),
            "ci": all_ci,
        },
        "jointly_unvetoed": {
            "n": len(joint_vals),
            "mean_delta": round(st.mean(joint_vals), 4) if joint_vals else None,
            "ci": joint_ci,
        },
        "fabrication": {
            "skill_veto_rate_pct": round(sk_veto, 2),
            "baseline_veto_rate_pct": round(bl_veto, 2),
            "veto_rate_delta_pct": round(st.mean(fab_task_diffs), 4),
            "veto_rate_delta_ci_pct": fab_ci,
            "skill_gen_fab_pct": round(100.0 * sk_gen_fab / sk_gen_tot, 2) if sk_gen_tot else None,
            "baseline_gen_fab_pct": round(100.0 * bl_gen_fab / bl_gen_tot, 2) if bl_gen_tot else None,
            "gen_fab_delta_pct": round(st.mean(task_gen_diffs), 4),
            "gen_fab_delta_ci_pct": gen_fab_ci,
        },
    }


def paired_bootstrap_ci(
    skill_report: dict,
    baseline_report: dict,
    *,
    n_boot: int = 2000,
    ci: float = 0.95,
    seed: int = 42,
) -> dict:
    """Compute paired task-level bootstrap CIs comparing a skill report vs baseline.

    Pairs strictly by sorted ``(skill, task_id)`` keys and refuses with
    ``PairedComparisonError`` if fingerprints, models, splits, seeds, synthetic
    status, or task sets do not match exactly.
    """
    for field in ("rubric_fingerprint", "scoring_fingerprint"):
        sv = skill_report.get(field)
        bv = baseline_report.get(field)
        if not sv or not bv or sv != bv:
            raise PairedComparisonError(
                f"{field} mismatch or missing: skill={sv!r}, baseline={bv!r}."
            )
    for field in ("task_set_sha256", "prompt_hash"):
        sv = skill_report.get(field)
        bv = baseline_report.get(field)
        if (sv is not None or bv is not None) and sv != bv:
            raise PairedComparisonError(
                f"{field} mismatch: skill={sv!r}, baseline={bv!r}."
            )
    if bool(skill_report.get("synthetic")) != bool(baseline_report.get("synthetic")):
        raise PairedComparisonError(
            f"cannot compare synthetic={skill_report.get('synthetic')!r} against "
            f"synthetic={baseline_report.get('synthetic')!r}."
        )
    if (
        "judge_temperature" in skill_report
        and "judge_temperature" in baseline_report
        and skill_report.get("judge_temperature") != baseline_report.get("judge_temperature")
    ):
        raise PairedComparisonError(
            f"judge_temperature mismatch: skill={skill_report.get('judge_temperature')}, "
            f"baseline={baseline_report.get('judge_temperature')}."
        )
    if (
        skill_report.get("model")
        and baseline_report.get("model")
        and skill_report.get("model") != baseline_report.get("model")
    ):
        raise PairedComparisonError(
            f"model mismatch: skill={skill_report.get('model')!r}, "
            f"baseline={baseline_report.get('model')!r}."
        )
    sk_jm = skill_report.get("judge_model") or skill_report.get("model")
    bl_jm = baseline_report.get("judge_model") or baseline_report.get("model")
    if sk_jm and bl_jm and sk_jm != bl_jm:
        raise PairedComparisonError(
            f"judge_model mismatch: skill={sk_jm!r}, baseline={bl_jm!r}."
        )

    sk_map = _pair_key_map(skill_report, "skill report")
    bl_map = _pair_key_map(baseline_report, "baseline report")
    if not sk_map or not bl_map:
        raise PairedComparisonError("both reports must contain at least one evaluated task.")
    if set(sk_map) != set(bl_map):
        only_sk = sorted(set(sk_map) - set(bl_map))
        only_bl = sorted(set(bl_map) - set(sk_map))
        raise PairedComparisonError(
            f"(skill, task_id) task set mismatch: only_in_skill={only_sk[:5]}, "
            f"only_in_baseline={only_bl[:5]}."
        )

    sorted_keys = sorted(sk_map)
    for k in sorted_keys:
        if sk_map[k]["split"] != bl_map[k]["split"]:
            raise PairedComparisonError(
                f"split mismatch on {k}: skill={sk_map[k]['split']!r}, baseline={bl_map[k]['split']!r}."
            )
        if sk_map[k]["seeds"] != bl_map[k]["seeds"]:
            raise PairedComparisonError(
                f"seeds mismatch on {k}: skill={sk_map[k]['seeds']!r}, baseline={bl_map[k]['seeds']!r}."
            )
        sk_w = {
            ck: round(float(cv.get("weight", 0.0)), 6)
            for ck, cv in (sk_map[k]["task"].get("criteria") or {}).items()
            if float(cv.get("weight", 0.0)) > 0
        }
        bl_w = {
            ck: round(float(cv.get("weight", 0.0)), 6)
            for ck, cv in (bl_map[k]["task"].get("criteria") or {}).items()
            if float(cv.get("weight", 0.0)) > 0
        }
        if (sk_w or bl_w) and sk_w != bl_w:
            raise PairedComparisonError(
                f"criterion weights mismatch on {k}: skill={sk_w!r}, baseline={bl_w!r}."
            )

    paired = [(skill, sk_map[(skill, tid)]["task"], bl_map[(skill, tid)]["task"]) for skill, tid in sorted_keys]
    overall = _paired_subset_metrics(paired, n_boot=n_boot, ci=ci, seed=seed)

    skills = sorted({s for s, _ in sorted_keys})
    per_skill: dict[str, dict] = {}
    for idx, skill in enumerate(skills):
        sub = [item for item in paired if item[0] == skill]
        per_skill[skill] = _paired_subset_metrics(sub, n_boot=n_boot, ci=ci, seed=seed + idx + 1)

    return {
        "n_boot": n_boot,
        "ci_level": ci,
        "seed": seed,
        "rubric_fingerprint": skill_report["rubric_fingerprint"],
        "scoring_fingerprint": skill_report["scoring_fingerprint"],
        "model": skill_report.get("model") or baseline_report.get("model"),
        "overall": overall,
        "per_skill": per_skill,
    }


def render_paired_comparison(comp: dict) -> None:
    print("=" * 72)
    print("  PAIRED BOOTSTRAP COMPARISON (skill vs baseline)")
    print("=" * 72)
    ov = comp["overall"]
    print(f"model={comp['model']}  n_tasks={ov['n_tasks']}  n_boot={comp['n_boot']}  ci={comp['ci_level']:.0%}")
    print(f"  skill_mean={ov['skill_mean']:.2f}   baseline_mean={ov['baseline_mean']:.2f}")
    print(f"  all-task paired delta        : {ov['all_tasks']['mean_delta']:+.3f}  CI={ov['all_tasks']['ci']}")
    ju = ov["jointly_unvetoed"]
    print(f"  jointly-unvetoed (n={ju['n']:<3})    : {ju['mean_delta']}  CI={ju['ci']}")
    fb = ov["fabrication"]
    print(
        f"  veto rate diff (sk - bl)     : {fb['veto_rate_delta_pct']:+.2f}%  "
        f"(sk={fb['skill_veto_rate_pct']}%, bl={fb['baseline_veto_rate_pct']}%)  "
        f"CI={fb['veto_rate_delta_ci_pct']}"
    )
    print("\n--- per skill ---")
    for skill, s in comp["per_skill"].items():
        sju = s["jointly_unvetoed"]
        sfb = s["fabrication"]
        print(
            f"  {skill:<24} n={s['n_tasks']:<3} delta={s['all_tasks']['mean_delta']:+.3f} "
            f"CI={s['all_tasks']['ci']}  unvetoed(n={sju['n']})={sju['mean_delta']} "
            f"CI={sju['ci']}  veto_diff={sfb['veto_rate_delta_pct']:+.1f}%"
        )
    print("=" * 72)


def main() -> int:
    configure_utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("report", type=Path)
    ap.add_argument("--compare", type=Path, default=None,
                    help="a second report, e.g. a 1-seed run against a 3-seed one")
    ap.add_argument("--compare-baseline", type=Path, default=None,
                    help="paired baseline report to compute task-level bootstrap CIs against")
    ap.add_argument("--bootstrap-iters", type=int, default=2000)
    ap.add_argument("--bootstrap-seed", type=int, default=42)
    ap.add_argument("--json", type=Path, default=None,
                    help="write paired comparison result as JSON")
    args = ap.parse_args()

    skill_raw = json.loads(args.report.read_text(encoding="utf-8"))
    if args.compare_baseline is not None:
        base_raw = json.loads(args.compare_baseline.read_text(encoding="utf-8"))
        try:
            comp = paired_bootstrap_ci(
                skill_raw,
                base_raw,
                n_boot=args.bootstrap_iters,
                seed=args.bootstrap_seed,
            )
        except PairedComparisonError as exc:
            print(f"REFUSING TO COMPARE: {exc}", file=sys.stderr)
            return 2
        render_paired_comparison(comp)
        if args.json:
            args.json.write_text(json.dumps(comp, indent=2), encoding="utf-8")
            print(f"comparison written to {args.json}")
        return 0

    try:
        a = analyse(skill_raw)
        b = analyse(json.loads(args.compare.read_text(encoding="utf-8"))) if args.compare else None
    except CapsNotReproducible as exc:
        # Refusing has to be visible from the command line, or the exit status
        # is the only signal and a reader running this by hand sees nothing.
        print(f"REFUSING TO ANALYSE: {exc}", file=sys.stderr)
        return 1
    render(a, b)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())