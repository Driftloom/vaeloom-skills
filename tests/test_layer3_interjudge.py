"""Tests for evals/layer3_interjudge.py credential order, precedence, retry, and post-cap estimand."""
from __future__ import annotations

import io
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import evals.layer3_interjudge as ij  # noqa: E402
from evals.layer3_judge import rubric_fingerprint, scoring_fingerprint  # noqa: E402


def _current_report(candidates_seed0: str = "Led the migration across [service count] services.") -> dict:
    spec = json.loads((REPO_ROOT / "evals" / "layer3_tasks.json").read_text(encoding="utf-8"))
    task_id = spec["skills"]["resume-bullet-writer"]["tasks"][0]["id"]
    return {
        "rubric_fingerprint": rubric_fingerprint(spec["rubric"]),
        "scoring_fingerprint": scoring_fingerprint(),
        "results": [{
            "skill": "resume-bullet-writer",
            "tasks": [{
                "id": task_id,
                "candidates": {"0": candidates_seed0},
                "criteria": {
                    "truthfulness": {"samples": [10]},
                    "agency": {"samples": [10]},
                    "impact": {"samples": [10]},
                },
            }],
        }],
    }


def test_stale_report_exits_two_before_credential_lookup(tmp_path: Path) -> None:
    stale = _current_report()
    stale["scoring_fingerprint"] = "0000000000000000"
    rpt = tmp_path / "stale.json"
    rpt.write_text(json.dumps(stale), encoding="utf-8")

    env = {
        k: v for k, v in os.environ.items()
        if not k.startswith(("SECOND_JUDGE_", "LLM_", "OPENAI_COMPATIBLE_"))
    }
    env["VAELOOM_NO_DOTENV"] = "1"
    env["PYTHONUTF8"] = "1"

    proc = subprocess.run(
        [sys.executable, str(REPO_ROOT / "evals" / "layer3_interjudge.py"), "--report", str(rpt)],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
    )
    assert proc.returncode == 2
    assert "scoring policy" in proc.stderr.lower() or "fatal" in proc.stderr.lower()


def test_load_env_precedence_cli_over_second_judge_over_llm(monkeypatch) -> None:
    monkeypatch.setenv("VAELOOM_NO_DOTENV", "1")
    monkeypatch.setenv("LLM_API_KEY", "llm-secret")
    monkeypatch.setenv("LLM_MODEL", "llm-model")
    monkeypatch.setenv("SECOND_JUDGE_API_KEY", "sj-secret")
    monkeypatch.setenv("SECOND_JUDGE_MODEL", "sj-model")
    monkeypatch.setenv("SECOND_JUDGE_BASE_URL", "https://sj.example/v1")

    cfg = ij.load_env()
    assert cfg["api_key"] == "sj-secret"
    assert cfg["model"] == "sj-model"
    assert cfg["base_url"] == "https://sj.example/v1"

    overridden = ij.load_env(second_model="cli-model", second_base_url="https://cli.example/v1/")
    assert overridden["model"] == "cli-model"
    assert overridden["base_url"] == "https://cli.example/v1"


def test_second_judge_retries_429_and_clamps_score(monkeypatch) -> None:
    calls = {"n": 0}
    monkeypatch.setattr(ij.time, "sleep", lambda _sec: None)

    class FakeResp:
        def __init__(self, body: dict):
            self._body = json.dumps(body).encode("utf-8")

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def read(self):
            return self._body

    def fake_urlopen(req, timeout=None):
        calls["n"] += 1
        assert req.headers.get("User-agent") == "curl/8.0"
        if calls["n"] == 1:
            raise urllib.error.HTTPError(
                req.full_url, 429, "Too Many Requests", {"Retry-After": "0.1"}, io.BytesIO(b"rate")
            )
        return FakeResp({"choices": [{"message": {"content": '{"score": 14, "rationale": "ok"}'}}]})

    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)
    judge = ij.SecondJudge("test-model", "https://example.invalid/v1", "key")
    score = judge.score(
        {"key": "agency", "label": "Agency", "anchors": {"0": "bad", "5": "mid", "10": "good"}},
        {"input": "Built internal tool.", "judge_question": "Clear?"},
        "Built internal reporting CLI.",
    )
    assert calls["n"] == 2
    assert score == 10


def test_main_computes_symmetric_seed0_raw_and_post_cap_agreement(tmp_path: Path, monkeypatch) -> None:
    # Candidate carries a named placeholder `[service count]`, so `impact` caps at 5.0
    # symmetrically on seed 0 while raw scores stay 10 vs 10 (raw exact 100%, post-cap 100%).
    rpt_path = tmp_path / "rpt.json"
    out_path = tmp_path / "ij_out.json"
    rpt_path.write_text(json.dumps(_current_report()), encoding="utf-8")

    monkeypatch.setenv("VAELOOM_NO_DOTENV", "1")
    monkeypatch.setenv("SECOND_JUDGE_API_KEY", "dummy-key")
    monkeypatch.setattr(ij.SecondJudge, "score", lambda self, criterion, task, candidate: 8)
    monkeypatch.setattr(sys, "argv", [
        "layer3_interjudge.py",
        "--report", str(rpt_path),
        "--json", str(out_path),
    ])
    rc = ij.main()
    assert rc == 0
    data = json.loads(out_path.read_text(encoding="utf-8"))
    assert data["compared"] == 3
    impact_pair = next(p for p in data["pairs"] if p["criterion"] == "impact")
    assert impact_pair["primary"] == 10 and impact_pair["second"] == 8
    assert impact_pair["primary_capped"] == 5.0 and impact_pair["second_capped"] == 5.0
    assert data["post_cap_exact_agreement_pct"] >= data["exact_agreement_pct"]
