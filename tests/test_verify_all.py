"""Contract and packaging tests for verify_all.py, pyproject.toml, and CI."""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import yaml

try:
    import tomllib
except ImportError:  # pragma: no cover
    import tomli as tomllib  # type: ignore[no-redef]

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import scripts.verify_all as verify_all  # noqa: E402


def test_build_steps_includes_all_ci_gates_and_optional_catalog() -> None:
    offline = verify_all.build_steps()
    labels = [label for label, _ in offline]
    assert "Pytest Suite" in labels
    assert "Two-Tier Catalog Fidelity" in labels
    assert "Layer 3 Catalog Stub Plumbing (30 skills)" in labels
    assert "Layer 3 Doc Figure Guard" in labels

    cat_cmd = next(cmd for label, cmd in offline if label == "Layer 3 Catalog Stub Plumbing (30 skills)")
    assert "--suite" in cat_cmd and "catalog" in cat_cmd

    fidelity_cmd = next(cmd for label, cmd in offline if label == "Two-Tier Catalog Fidelity")
    assert "--require-catalog" not in fidelity_cmd

    fake_catalog = REPO_ROOT / "catalog_contract.json"
    with_catalog = verify_all.build_steps(catalog=fake_catalog, min_score=50.0)
    fidelity_with_cat = next(cmd for label, cmd in with_catalog if label == "Two-Tier Catalog Fidelity")
    assert "--catalog" in fidelity_with_cat
    assert "--require-catalog" in fidelity_with_cat
    score_cmd = next(cmd for label, cmd in with_catalog if label == "Layer 1 Skill Scorecard")
    assert "50.0" in score_cmd


def test_verify_all_dry_run_exits_zero() -> None:
    proc = subprocess.run(
        [sys.executable, str(REPO_ROOT / "scripts" / "verify_all.py"), "--dry-run"],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env={**os.environ, "PYTHONUTF8": "1"},
    )
    assert proc.returncode == 0, proc.stderr or proc.stdout
    assert "VAELOOM-SKILLS OFFLINE VERIFICATION SUITE" in proc.stdout
    assert "cross-repo catalog comparison SKIPPED" in proc.stdout


def test_pyproject_declares_flat_layout_packaging() -> None:
    pyproject = tomllib.loads((REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert "build-system" in pyproject
    assert pyproject["tool"]["setuptools"]["packages"]["find"]["include"] == ["lib*", "evals*"]


def test_ci_workflow_runs_full_pytest_directory_and_catalog_check() -> None:
    ci = yaml.safe_load((REPO_ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8"))
    commands = "\n".join(
        s.get("run", "")
        for job in ci["jobs"].values()
        for s in job["steps"]
    )
    assert "pytest tests/ -v" in commands
    assert "scripts/check_catalog_fidelity.py" in commands
    assert "evals/layer3_judge.py --suite catalog --backend stub --split held_out --seeds 3" in commands


def test_live_workflow_exposes_suite_and_skills_inputs() -> None:
    live = yaml.safe_load(
        (REPO_ROOT / ".github" / "workflows" / "skills-layer3-live.yml").read_text(encoding="utf-8")
    )
    # PyYAML parses bare `on:` as boolean True unless quoted.
    trigger = live.get("on") or live.get(True)
    inputs = trigger["workflow_dispatch"]["inputs"]
    assert inputs["suite"]["options"] == ["bullet", "catalog", "all"]
    assert inputs["suite"]["default"] == "bullet"
    assert "skills" in inputs
    live_step = next(
        s for s in live["jobs"]["judge"]["steps"] if s.get("name") == "Live judging"
    )
    run_script = live_step["run"]
    assert "^[a-z0-9][a-z0-9-]*$" in run_script
    assert "INPUT_SKILLS_CLEAN" in run_script
    assert "SEEN_SKILLS" in run_script
    assert "syn is False" in run_script
