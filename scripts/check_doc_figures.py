"""Assert every quoted figure in docs/layer3-judging.md against the committed reports.

A document that quotes numbers nothing checks is the same defect the variance
analyser exists to prevent, one level up. This asserts the doc's claims against
the live reports and the analyser's own output, so a stale figure fails CI
instead of surviving until someone re-reads the prose.

It exists because it already caught two: the 1-seed mean for
`resume-bullet-writer` was quoted as 5.44 when the regenerated report read 7.35,
and the per-generation fabrication rate was written as 25% against an analyser
output of 25.0%.

Limitation, stated rather than papered over: this checks that each figure is
*present* in the prose, not that it appears in the right place. If a figure is
quoted in two places and only one is wrong, a single correct occurrence satisfies
the check. That is why the number appears both in the results tables and in the
prose -- there is no anchor to tie a figure to its claim. Making it positional
would mean hand-maintaining a map of which line asserts what, which drifts for its
own reasons. Treat this as a floor on doc accuracy, not a proof of it.

Run:  python scripts/check_doc_figures.py
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOC = ROOT / "docs" / "layer3-judging.md"
README = ROOT / "README.md"
ONE_SEED = "layer3-live-report.json"
THREE_SEED = "layer3-live-s3.json"
INTERJUDGE = "layer3-interjudge.json"
FRESH_INTERJUDGE = "layer3-interjudge-fresh.json"
PHASE_D_SKILL = "layer3-skill-s3.json"
PHASE_D_BASELINE = "layer3-baseline-s3.json"
PHASE_D_PAIRED = "layer3-paired-comparison.json"

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "evals") not in sys.path:
    sys.path.insert(0, str(ROOT / "evals"))
from evals.env_config import configure_utf8_stdio  # noqa: E402
from layer3_variance import analyse  # noqa: E402


def _pct_variants(pct: float) -> tuple[str, str]:
    rounded = f"{round(float(pct))}%"
    one_dp = f"{float(pct):.1f}%"
    return rounded, one_dp


def interjudge_figures(filename: str = INTERJUDGE, *, fresh: bool = False) -> list[dict]:
    """Structured claims quoted from a committed inter-judge report, if present."""
    path = ROOT / filename
    if not path.is_file():
        return []
    d = json.loads(path.read_text(encoding="utf-8"))
    prefix = "fresh inter-judge" if fresh else "inter-judge"
    ctx = ("fresh", "agreement") if fresh else ("second model", "agreement", "inter-judge", "after")
    lo_pct, hi_pct = _pct_variants(d["exact_agreement_pct"])
    out = [
        {"label": f"{prefix} exact agreement", "variants": (lo_pct, hi_pct), "keywords": ctx},
    ]
    if not fresh:
        out.append({
            "label": f"{prefix} mean difference",
            "variants": (f"{d['mean_abs_delta']:.2f}",),
            "keywords": ("mean", "difference", "agreement"),
        })
        out.append({
            "label": f"{prefix} worst difference",
            "variants": (str(d["worst_delta"]),),
            "keywords": ("worst", "disagree", "|", "agreement"),
        })
        for key, value in d["per_criterion_mean_delta"].items():
            out.append({
                "label": f"{prefix} delta {key}",
                "variants": (f"{value:.2f}",),
                "keywords": (key,),
            })
    else:
        weakest = d.get("weakest_criterion")
        if weakest and weakest in d.get("per_criterion_mean_delta", {}):
            val = float(d["per_criterion_mean_delta"][weakest])
            out.append({
                "label": f"{prefix} {weakest} divergence",
                "variants": (f"{val:.2f}",),
                "keywords": ("fresh", weakest),
            })
    return out


def _variants(value: float) -> tuple[str, str]:
    """Both renderings of a float that does not land exactly on two places.

    The analyser prints Python's round-half-even while the report stores
    round-half-up, so 6.105 can appear as either 6.10 or 6.11. The prose may use
    either; forcing one would put a number in the doc that neither tool emits.

    Always exactly two, never one. Adding 0.01 does not always change the
    rendered string: 3.555 formats as "3.56", and 3.555 + 0.01 is 3.564999... in
    binary floating point, which also formats as "3.56". Returning a single
    element in that case made this function's arity depend on the data, so every
    call site unpacking two values raised ValueError on whichever report happened
    to contain such a mean -- the checker crashed rather than reporting, which is
    the one failure this script exists to prevent. A repeated render is harmless:
    accepting either rendering when they coincide is the same test as accepting one.
    """
    lo, hi = f"{value:.2f}", f"{value + 0.01:.2f}"
    return lo, hi


def build_claim_specs(
    a1: dict,
    a3: dict,
    interjudge_claims: list[dict] | None = None,
) -> list[dict]:
    """Build labeled doc claims with local context keywords so wrong-slot swaps fail."""
    claims: list[dict] = []

    def need(label: str, needle: str, alt: str | None = None, keywords: tuple[str, ...] = ()) -> None:
        variants = (needle, alt) if (alt and alt != needle) else (needle,)
        claims.append({"label": label, "variants": variants, "keywords": keywords})

    for skill, mean in a3["skill_means"].items():
        lo, hi = _variants(mean)
        need(f"3-seed mean {skill}", lo, hi, keywords=(skill, "3-seed", "3 seed", "per-seed"))
    for skill, mean in a1["skill_means"].items():
        lo, hi = _variants(mean)
        need(f"1-seed mean {skill}", lo, hi, keywords=(skill, "1-seed", "1 seed"))

    lo, hi = _variants(a3["between_skill_gap"])
    need("between-skill gap", lo, hi, keywords=("gap", "between-skill", "ordering"))
    need("max mean swing", f"{a3['max_mean_swing']}", keywords=("swing", "gap"))
    if a3["gap_over_swing"]:
        need("gap/swing ratio", f"{a3['gap_over_swing']:.1f}×", f"{a3['gap_over_swing']:.1f}x", keywords=("ratio", "swing", "gap"))

    need("per-generation fabrication", f"{a3['fabrication_rate_per_generation']}%", keywords=("fabricat", "generation"))
    need("task-level fabrication", f"{a3['veto_rate_worst_case']}%", keywords=("task", "veto", "fabricat"))
    need(
        "fabrication numerator",
        f"{a3['fabricating_generations']} of {a3['generations']}",
        f"{a3['fabricating_generations']}/{a3['generations']}",
        keywords=("fabricat", "generation"),
    )

    need(
        "full-range disagreements",
        f"{a3['full_range_disagreements']} of {a3['criterion_task_pairs']}",
        keywords=("full", "range"),
    )
    need("full-range rate", f"{a3['full_range_rate']}%", keywords=("full", "range"))

    for skill in a3["skill_means"]:
        u = a3["unvetoed_means"][skill]
        if u is None:
            need(f"unvetoed mean {skill}", "n/a", keywords=(skill, "unvetoed", "vetoed"))
        else:
            need(f"unvetoed mean {skill}", f"{u:.2f}", f"{u + 0.01:.2f}", keywords=(skill, "unvetoed"))

    for skill, means in a3["per_skill_seed_means"].items():
        need(
            f"per-seed means {skill}",
            "`[" + ", ".join(_variants(m)[0] for m in means) + "]`",
            "`[" + ", ".join(_variants(m)[-1] for m in means) + "]`",
            keywords=(skill, "per-seed", "seed"),
        )

    need("criterion-task pairs", f"{a3['criterion_task_pairs']}", keywords=("criterion-task", "pairs"))

    for item in (interjudge_claims or []):
        claims.append(item)
    return claims


def _paragraphs(text: str) -> list[str]:
    """Split markdown into logical blocks (blank-line blocks plus individual table lines)."""
    blocks = [b.strip() for b in re.split(r"\r?\n\s*\r?\n", text) if b.strip()]
    lines = [line.strip() for line in text.splitlines() if "|" in line]
    return blocks + lines


def verify_claims(doc_text: str, claims: list[dict]) -> list[tuple[dict, bool]]:
    """Verify every claim appears in a block matching its domain keywords."""
    blocks = [(b, b.lower()) for b in _paragraphs(doc_text)]
    results: list[tuple[dict, bool]] = []
    for claim in claims:
        kws = tuple(k.lower() for k in claim.get("keywords", ()))
        variants = claim["variants"]
        ok = False
        for raw_block, low_block in blocks:
            if kws and not any(kw in low_block for kw in kws):
                continue
            if any(v in raw_block for v in variants):
                ok = True
                break
        results.append((claim, ok))
    return results


def paired_benchmark_claims(
    skill_file: str = PHASE_D_SKILL,
    baseline_file: str = PHASE_D_BASELINE,
    paired_file: str = PHASE_D_PAIRED,
) -> list[dict]:
    """Structured claims for README Measured Benchmark backed by Phase D paired reports."""
    sk_path = ROOT / skill_file
    bl_path = ROOT / baseline_file
    pr_path = ROOT / paired_file
    if not (sk_path.is_file() and bl_path.is_file() and pr_path.is_file()):
        return []
    a_sk = analyse(json.loads(sk_path.read_text(encoding="utf-8")))
    a_bl = analyse(json.loads(bl_path.read_text(encoding="utf-8")))
    paired = json.loads(pr_path.read_text(encoding="utf-8"))
    ov = paired["overall"]
    ov_all = ov["all_tasks"]
    claims: list[dict] = [
        {
            "label": "Phase D overall skill mean",
            "variants": (f"{ov['skill_mean']:.2f}",),
            "keywords": ("overall", "paired", "mean"),
        },
        {
            "label": "Phase D overall baseline mean",
            "variants": (f"{ov['baseline_mean']:.2f}",),
            "keywords": ("overall", "paired", "mean"),
        },
        {
            "label": "Phase D overall paired delta",
            "variants": (f"+{ov_all['mean_delta']:.2f}", f"{ov_all['mean_delta']:.2f}", f"+{ov_all['mean_delta']}"),
            "keywords": ("overall", "delta", "paired"),
        },
        {
            "label": "Phase D skill per-generation fabrication",
            "variants": _pct_variants(a_sk["fabrication_rate_per_generation"]),
            "keywords": ("fabrication", "per-generation", "skill"),
        },
        {
            "label": "Phase D baseline per-generation fabrication",
            "variants": _pct_variants(a_bl["fabrication_rate_per_generation"]),
            "keywords": ("fabrication", "per-generation", "baseline"),
        },
        {
            "label": "Phase D skill task veto rate",
            "variants": _pct_variants(a_sk["veto_rate_worst_case"]),
            "keywords": ("veto", "fabrication", "task"),
        },
        {
            "label": "Phase D baseline task veto rate",
            "variants": _pct_variants(a_bl["veto_rate_worst_case"]),
            "keywords": ("veto", "fabrication", "task"),
        },
    ]
    for skill, mean in sorted(a_sk["skill_means"].items()):
        sk_ov = paired["per_skill"][skill]["all_tasks"]
        claims.append({
            "label": f"Phase D mean {skill}",
            "variants": _variants(mean),
            "keywords": (skill,),
        })
        delta = sk_ov["mean_delta"]
        sign = "+" if delta >= 0 else ""
        claims.append({
            "label": f"Phase D delta {skill}",
            "variants": (f"{sign}{delta:.2f}", f"{delta:.2f}"),
            "keywords": (skill,),
        })
    return claims


def main() -> int:
    configure_utf8_stdio()
    import argparse

    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--require-readme", action="store_true",
                    help="fail if README.md Measured Benchmark section is absent or mismatched")
    args = ap.parse_args()

    for report in (ONE_SEED, THREE_SEED):
        if not (ROOT / report).is_file():
            print(f"FATAL: {report} is missing; cannot verify the docs against data",
                  file=sys.stderr)
            return 1

    doc = DOC.read_text(encoding="utf-8")
    a1 = analyse(json.loads((ROOT / ONE_SEED).read_text(encoding="utf-8")))
    a3 = analyse(json.loads((ROOT / THREE_SEED).read_text(encoding="utf-8")))
    ij_claims = interjudge_figures(INTERJUDGE, fresh=False) + interjudge_figures(FRESH_INTERJUDGE, fresh=True)
    claims = build_claim_specs(a1, a3, ij_claims)
    checked = verify_claims(doc, claims)
    missing = [c for c, ok in checked if not ok]

    for claim, ok in checked:
        variants = claim["variants"]
        alt_suffix = f" (or {variants[1]})" if len(variants) > 1 else ""
        print(f"{'ok  ' if ok else 'MISS'}  {claim['label']:<42} {variants[0]}{alt_suffix}")

    if README.is_file():
        readme_text = README.read_text(encoding="utf-8")
        has_benchmark = bool(re.search(r"^##\s+.*Measured Benchmark", readme_text, re.IGNORECASE | re.MULTILINE))
        if has_benchmark or args.require_readme:
            section = re.split(r"^##\s+.*Measured Benchmark.*$", readme_text, maxsplit=1, flags=re.IGNORECASE | re.MULTILINE)
            bench_text = section[1].split("\n---", 1)[0] if len(section) > 1 else ""
            bench_claims = paired_benchmark_claims() or [
                c for c in claims
                if c["label"].startswith(("per-generation fabrication", "3-seed mean", "unvetoed mean"))
            ]
            bench_res = verify_claims(bench_text, bench_claims)
            for claim, ok in bench_res:
                if not ok:
                    missing.append({"label": f"README {claim['label']}", "variants": claim["variants"]})
            print(f"\nREADME benchmark claims: {sum(1 for _, ok in bench_res if ok)}/{len(bench_res)} verified")

    print(f"\n{len(checked) - len([c for c in missing if not c['label'].startswith('README ')])}/{len(checked)} doc figures verified")
    if missing:
        print("\nSTALE OR MISSING -- docs disagree with the data:")
        for c in missing:
            print(f"  {c['label']}: expected {c['variants'][0]!r}")
        return 1

    print(f"gap={a3['between_skill_gap']} swing={a3['max_mean_swing']} "
          f"ratio={a3['gap_over_swing']} supported={a3['ordering_supported']}")
    print(f"fabrication {a3['fabricating_generations']}/{a3['generations']} "
          f"= {a3['fabrication_rate_per_generation']}%")
    print(f"headline misattributes fabrication: "
          f"{a3['headline_mean_misattributes_fabrication']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())