"""Unit tests for scripts/check_doc_figures.py rounding, None safety, and claim binding."""
from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import scripts.check_doc_figures as cdf  # noqa: E402


def _minimal_analyse(unvetoed_rbw: float | None = 5.49) -> dict:
    return {
        "skill_means": {"resume-bullet-writer": 4.12, "resume-quantifier": 6.47},
        "between_skill_gap": 2.36,
        "max_mean_swing": 0.0,
        "gap_over_swing": None,
        "fabrication_rate_per_generation": 6.7,
        "veto_rate_worst_case": 10.0,
        "fabricating_generations": 2,
        "generations": 30,
        "full_range_disagreements": 0,
        "criterion_task_pairs": 30,
        "full_range_rate": 0.0,
        "unvetoed_means": {"resume-bullet-writer": unvetoed_rbw, "resume-quantifier": 6.47},
        "per_skill_seed_means": {
            "resume-bullet-writer": [4.12, 4.12, 4.12],
            "resume-quantifier": [6.47, 6.47, 6.47],
        },
    }


def test_interjudge_percentage_rounds_cleanly_without_truncation(tmp_path: Path, monkeypatch) -> None:
    ij = tmp_path / "ij.json"
    ij.write_text(json.dumps({
        "exact_agreement_pct": 66.7,
        "mean_abs_delta": 2.17,
        "worst_delta": 10,
        "per_criterion_mean_delta": {"impact": 3.0},
        "weakest_criterion": "impact",
    }), encoding="utf-8")
    monkeypatch.setattr(cdf, "ROOT", tmp_path)
    figs = cdf.interjudge_figures("ij.json", fresh=True)
    pct_claim = next(c for c in figs if "exact agreement" in c["label"])
    assert "67%" in pct_claim["variants"]
    assert "66.7%" in pct_claim["variants"]
    assert "66%" not in pct_claim["variants"]


def test_none_unvetoed_mean_formats_as_na_without_type_error() -> None:
    claims = cdf.build_claim_specs(_minimal_analyse(None), _minimal_analyse(None))
    rbw_unvetoed = next(c for c in claims if c["label"] == "unvetoed mean resume-bullet-writer")
    assert rbw_unvetoed["variants"] == ("n/a",)


def test_verify_claims_rejects_right_number_on_wrong_claim_label() -> None:
    claims = [{"label": "between-skill gap", "variants": ("2.36",), "keywords": ("gap", "between-skill")}]
    wrong_doc = "Random prose section: latency measured 2.36ms in unrelated test."
    right_doc = "The between-skill gap is **2.36** across seeds."
    assert cdf.verify_claims(wrong_doc, claims)[0][1] is False
    assert cdf.verify_claims(right_doc, claims)[0][1] is True


def test_paired_benchmark_claims_bind_phase_d_readme_figures() -> None:
    if not (cdf.ROOT / cdf.PHASE_D_PAIRED).is_file():
        return
    claims = cdf.paired_benchmark_claims()
    assert len(claims) >= 13
    readme_text = (cdf.ROOT / "README.md").read_text(encoding="utf-8")
    section = __import__("re").split(r"^##\s+.*Measured Benchmark.*$", readme_text, maxsplit=1, flags=__import__("re").IGNORECASE | __import__("re").MULTILINE)
    bench_text = section[1].split("\n---", 1)[0] if len(section) > 1 else ""
    results = cdf.verify_claims(bench_text, claims)
    misses = [c["label"] for c, ok in results if not ok]
    assert not misses, f"README Measured Benchmark missing claims: {misses}"
