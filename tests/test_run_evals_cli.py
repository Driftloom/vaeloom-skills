"""Tests for evals/run_evals.py CLI filters and evals/env_config.py precedence."""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from evals.env_config import parse_dotenv, resolve_env  # noqa: E402


def _run_evals(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(REPO_ROOT / "evals" / "run_evals.py"), *args],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env={**os.environ, "PYTHONUTF8": "1"},
    )


def test_run_evals_filters_by_skill_and_writes_json(tmp_path: Path) -> None:
    out = tmp_path / "eval_out.json"
    proc = _run_evals("--skill", "ats-audit", "--json", str(out))
    assert proc.returncode == 0, proc.stderr or proc.stdout
    payload = json.loads(out.read_text(encoding="utf-8"))
    assert payload["skill_filter"] == "ats-audit"
    assert payload["total"] >= 1
    assert payload["passed"] == payload["total"]
    assert all(r["skill"] == "ats-audit" for r in payload["results"])


def test_run_evals_unknown_skill_exits_two() -> None:
    proc = _run_evals("--skill", "nonexistent-skill-slug")
    assert proc.returncode == 2
    assert "unknown skill" in proc.stderr


def test_env_config_respects_process_precedence_and_no_dotenv(tmp_path: Path, monkeypatch) -> None:
    dotenv = tmp_path / ".env"
    dotenv.write_text(
        "\ufeff"
        'OPENAI_COMPATIBLE_BASE_URL="https://from-dotenv.example/v1"\n'
        "OPENAI_COMPATIBLE_API_KEY='dotenv-secret'\n"
        "OPENAI_COMPATIBLE_MODEL=dotenv-model\n",
        encoding="utf-8",
    )
    parsed = parse_dotenv(dotenv)
    assert parsed["OPENAI_COMPATIBLE_BASE_URL"] == "https://from-dotenv.example/v1"
    assert parsed["OPENAI_COMPATIBLE_API_KEY"] == "dotenv-secret"

    monkeypatch.delenv("VAELOOM_NO_DOTENV", raising=False)
    monkeypatch.setenv("OPENAI_COMPATIBLE_MODEL", "process-override-model")
    resolved = resolve_env(repo_root=tmp_path)
    assert resolved["OPENAI_COMPATIBLE_BASE_URL"] == "https://from-dotenv.example/v1"
    assert resolved["OPENAI_COMPATIBLE_MODEL"] == "process-override-model"

    monkeypatch.setenv("VAELOOM_NO_DOTENV", "1")
    monkeypatch.delenv("OPENAI_COMPATIBLE_BASE_URL", raising=False)
    isolated = resolve_env(("OPENAI_COMPATIBLE_BASE_URL", "OPENAI_COMPATIBLE_MODEL"), repo_root=tmp_path)
    assert "OPENAI_COMPATIBLE_BASE_URL" not in isolated
    assert isolated["OPENAI_COMPATIBLE_MODEL"] == "process-override-model"
