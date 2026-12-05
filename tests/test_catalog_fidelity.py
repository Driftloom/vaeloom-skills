"""Offline unit & CLI contract tests for scripts/check_catalog_fidelity.py."""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = REPO_ROOT / "scripts" / "check_catalog_fidelity.py"
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import scripts.check_catalog_fidelity as fidelity  # noqa: E402


def _run_fidelity(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env={**os.environ, "PYTHONUTF8": "1"},
    )


def test_standalone_omitted_catalog_reports_skipped_and_writes_json(tmp_path: Path) -> None:
    report_path = tmp_path / "fidelity.json"
    proc = _run_fidelity("--json", str(report_path))
    assert proc.returncode == 0, proc.stderr or proc.stdout
    assert "SKIPPED:" in proc.stdout
    data = json.loads(report_path.read_text(encoding="utf-8"))
    assert data["status"] == "SKIPPED"
    assert data["catalog_compared"] is False
    assert data["repo_skills"] >= 33
    assert data["repo_failures"] == {}
    assert data["contract_failures"] == []


def test_require_catalog_fails_when_catalog_missing(tmp_path: Path) -> None:
    proc = _run_fidelity("--require-catalog", "--catalog", str(tmp_path / "missing.py"))
    assert proc.returncode == 1
    assert "RESULT: FAIL" in proc.stdout


def test_validate_repo_invariants_flags_malformed_skill_and_contract(tmp_path: Path, monkeypatch) -> None:
    skills_dir = tmp_path / "skills"
    bad_dir = skills_dir / "broken-skill"
    bad_dir.mkdir(parents=True)
    (bad_dir / "SKILL.md").write_text("---\nname: wrong-name\ndescription: short\n---\n# Broken\n", encoding="utf-8")

    monkeypatch.setattr(fidelity, "SKILLS_DIR", skills_dir)
    monkeypatch.setattr(fidelity, "CONTRACT_PATH", tmp_path / "catalog_contract.json")

    repo_failures, contract_failures = fidelity.validate_repo_invariants(
        {"broken-skill"},
        {
            "repo_only": {"skills": []},
            "catalog_only": {"skills": []},
            "condensed_only_triggers": {"skills": []},
        },
    )
    assert "broken-skill" in repo_failures
    assert any("frontmatter name" in msg for msg in repo_failures["broken-skill"])
    assert any("missing canonical sections" in msg for msg in repo_failures["broken-skill"])
    assert any("repo_only + shared" in msg for msg in contract_failures)


def test_check_flags_scope_triggers_budget_and_low_overlap() -> None:
    full_meta = {
        "required_scope": "memory.read",
        "triggers": ["tailor resume", "ats keywords"],
    }
    full_body = (
        "## Mission\nHelp tailor resumes accurately.\n"
        "## Operating Rules\nKeep every fact grounded in the source resume.\n"
        "## Triggers\n- tailor resume\n"
        "## Output Contract\nReturn tailored bullets cleanly.\n"
    )
    bad_entry = SimpleNamespace(
        required_scope="workspace.write",
        triggers=("only one",),
        markdown_doc="## Mission\n" + ("completely unrelated banana xylophone quantum " * 400),
    )
    problems, overlap = fidelity.check("dummy-skill", full_body, full_meta, bad_entry)
    assert any("required_scope differs" in p for p in problems)
    assert any("lost triggers" in p for p in problems)
    assert any("missing '## Operating Rules'" in p for p in problems)
    assert any("budget" in p for p in problems)
    assert any("does not look derived" in p for p in problems)
    assert overlap < 0.40
