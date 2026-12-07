#!/usr/bin/env python3
"""Unified offline local verification suite mirroring all CI gates.

Runs the full zero-spend repository gate in sequence:
1. Pytest unit & contract suite (`pytest tests/ -v`)
2. Layer 2 deterministic behavioral evals (`evals/run_evals.py`)
3. Layer 1 skill scorecard ratchet (`scripts/score_skills.py --min-score 45.0`)
4. Two-tier catalog fidelity check (runs repo checks standalone with explicit SKIPPED catalog notice, or compares --catalog when provided)
5. Layer 3 judging harness synthetic stub self-check (`--backend stub`)
6. Layer 3 committed variance & doc-figure integrity checks (`check_doc_figures.py`)
7. Committed inter-judge JSON sanity checks (`layer3-interjudge.json` & `layer3-interjudge-fresh.json`)
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
from evals.env_config import configure_utf8_stdio  # noqa: E402

configure_utf8_stdio()


def _check_interjudge_reports() -> int:
    for rel in ("layer3-interjudge.json", "layer3-interjudge-fresh.json"):
        path = REPO_ROOT / rel
        if not path.is_file():
            print(f"WARN: optional {rel} not present", file=sys.stderr)
            continue
        d = json.loads(path.read_text(encoding="utf-8"))
        assert d["worst_delta"] <= 10, f"{rel}: worst_delta={d['worst_delta']}"
        assert d["weakest_criterion"] in d["per_criterion_mean_delta"], rel
        print(
            f"ok  {rel}: exact={d['exact_agreement_pct']}%  "
            f"weakest={d['weakest_criterion']} ({d['per_criterion_mean_delta'][d['weakest_criterion']]})"
        )
    return 0


def build_steps(catalog: Path | None = None, min_score: float = 45.0) -> list[tuple[str, list[str]]]:
    fidelity_cmd = [sys.executable, "scripts/check_catalog_fidelity.py"]
    if catalog is not None:
        fidelity_cmd.extend(["--catalog", str(catalog), "--require-catalog"])

    return [
        ("Pytest Suite", [sys.executable, "-m", "pytest", "tests/", "-v"]),
        ("Layer 2 Behavioural Evals", [sys.executable, "evals/run_evals.py"]),
        ("Layer 1 Skill Scorecard", [sys.executable, "scripts/score_skills.py", "--min-score", str(min_score), "--quiet"]),
        ("Two-Tier Catalog Fidelity", fidelity_cmd),
        ("Layer 3 Stub Plumbing", [sys.executable, "evals/layer3_judge.py", "--backend", "stub", "--split", "held_out", "--seeds", "3"]),
        ("Layer 3 Catalog Stub Plumbing (30 skills)", [sys.executable, "evals/layer3_judge.py", "--suite", "catalog", "--backend", "stub", "--split", "held_out", "--seeds", "3"]),
        ("Layer 3 Committed Variance", [sys.executable, "evals/layer3_variance.py", "layer3-live-s3.json", "--compare", "layer3-live-report.json"]),
        ("Layer 3 Doc Figure Guard", [sys.executable, "scripts/check_doc_figures.py"]),
    ]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--catalog", type=Path, default=None, help="Optional path to Vaeloom skill_catalog_service.py")
    ap.add_argument("--min-score", type=float, default=45.0, help="Layer 1 minimum scorecard floor")
    ap.add_argument("--dry-run", action="store_true", help="Print planned verification steps without executing")
    args = ap.parse_args()

    steps = build_steps(catalog=args.catalog, min_score=args.min_score)
    env = {**os.environ, "PYTHONUTF8": "1"}

    print("=" * 72)
    print("   VAELOOM-SKILLS OFFLINE VERIFICATION SUITE")
    print("=" * 72)
    for idx, (label, cmd) in enumerate(steps, start=1):
        print(f"\n[{idx}/{len(steps) + 1}] {label}: {' '.join(cmd)}")
        if args.dry_run:
            continue
        proc = subprocess.run(cmd, cwd=str(REPO_ROOT), env=env)
        if proc.returncode != 0:
            print(f"\nFAIL at step [{idx}] {label} (exit {proc.returncode})", file=sys.stderr)
            return proc.returncode

    print(f"\n[{len(steps) + 1}/{len(steps) + 1}] Committed Inter-Judge Artifact Check")
    if not args.dry_run:
        rc = _check_interjudge_reports()
        if rc != 0:
            return rc

    print("\n" + "=" * 72)
    if args.catalog is None:
        print("RESULT: PASS (offline checks passed; cross-repo catalog comparison SKIPPED)")
    else:
        print("RESULT: PASS (all offline + cross-repo catalog checks passed)")
    print("=" * 72)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
