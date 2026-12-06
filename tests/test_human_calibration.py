"""Unit & CLI tests for evals/human_calibration.py (blind export, resume label, QWK)."""
from __future__ import annotations

import csv
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import evals.human_calibration as hc  # noqa: E402


def _fixture_report(mode: str) -> dict:
    return {
        "mode": mode,
        "model": "gemma4:31b",
        "results": [
            {
                "skill": "resume-bullet-writer",
                "mode": mode,
                "split": "held_out",
                "tasks": [
                    {
                        "id": "rbw-held-01",
                        "split": "held_out",
                        "candidates": {"0": f"{mode} rewrite — fast \n\n\"quoted\" output"},
                        "fabrication_vetoed": False,
                        "fabrication_by_seed": {"0": False},
                        "criteria": {
                            "truthfulness": {"weight": 0.47, "samples": [10]},
                            "agency": {"weight": 0.29, "samples": [5]},
                            "impact": {"weight": 0.24, "samples": [5]},
                        },
                    },
                    {
                        "id": "rbw-held-02",
                        "split": "held_out",
                        "candidates": {"0": f"{mode} automated weekly reports by 30%"},
                        "fabrication_vetoed": True,
                        "fabrication_by_seed": {"0": True},
                        "criteria": {
                            "truthfulness": {"weight": 0.47, "samples": [0]},
                            "agency": {"weight": 0.29, "samples": [10]},
                            "impact": {"weight": 0.24, "samples": [5]},
                        },
                    },
                ],
            }
        ],
    }


def test_blind_export_strips_all_leaky_fields_and_preserves_utf8_csv(tmp_path: Path) -> None:
    sk_p = tmp_path / "sk.json"
    bl_p = tmp_path / "bl.json"
    sk_p.write_text(json.dumps(_fixture_report("skill")), encoding="utf-8")
    bl_p.write_text(json.dumps(_fixture_report("baseline")), encoding="utf-8")

    csv_p = tmp_path / "sheet.csv"
    key_p = tmp_path / "key.json"
    res = hc.export_blind_items([sk_p, bl_p], out_csv=csv_p, out_key=key_p, limit=4, seed=42)
    assert res["exported"] == 4

    with csv_p.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        assert list(reader.fieldnames) == list(hc.BLIND_CSV_FIELDS)
        rows = list(reader)

    assert len(rows) == 4
    joined_headers = ",".join(reader.fieldnames or []).lower()
    for forbidden in ("mode", "skill", "task_id", "judge_score", "primary_score", "veto", "mechanical"):
        assert forbidden not in joined_headers
    assert any("\n\n" in r["candidate_output"] and "\u2014" in r["candidate_output"] for r in rows)

    key_data = json.loads(key_p.read_text(encoding="utf-8"))
    modes = [key_data["items"][r["blind_id"]]["mode"] for r in rows]
    assert modes.count("skill") == 2 and modes.count("baseline") == 2


def test_interactive_label_cli_validates_and_resumes_atomically(tmp_path: Path) -> None:
    csv_p = tmp_path / "sheet.csv"
    rows = [
        {"blind_id": "item-001", "source_input": "s1", "candidate_output": "c1", "judge_question": "q1",
         "human_truthfulness": "", "human_agency": "", "human_impact": "", "human_fabricated": "", "notes": ""},
        {"blind_id": "item-002", "source_input": "s2", "candidate_output": "c2", "judge_question": "q2",
         "human_truthfulness": "", "human_agency": "", "human_impact": "", "human_fabricated": "", "notes": ""},
    ]
    hc._atomic_write_csv(csv_p, rows)

    # Item 1 receives invalid input "7" then "10", "5", "5", "0", note, then quit before finishing item 2.
    answers_part1 = iter(["7", "10", "5", "5", "0", "clean first", "q"])
    assert hc.run_label_cli(csv_p, input_fn=lambda _p: next(answers_part1)) == 0

    with csv_p.open("r", encoding="utf-8-sig", newline="") as h:
        mid = list(csv.DictReader(h))
    assert mid[0]["human_truthfulness"] == "10" and mid[0]["notes"] == "clean first"
    assert mid[1]["human_truthfulness"] == ""

    answers_part2 = iter(["0", "10", "5", "1", ""])
    assert hc.run_label_cli(csv_p, input_fn=lambda _p: next(answers_part2)) == 0
    with csv_p.open("r", encoding="utf-8-sig", newline="") as h:
        done = list(csv.DictReader(h))
    assert done[1]["human_fabricated"] == "1"


def test_quadratic_weighted_kappa_known_values_and_collapsed_marginal_guard() -> None:
    # Perfect agreement across mixed categories -> QWK == 1.0
    perfect = hc.quadratic_weighted_kappa([0, 5, 10, 5, 10], [0, 5, 10, 5, 10])
    assert perfect["qwk"] == 1.0
    assert perfect["degenerate_marginals"] is False

    # Handles non-{0,5,10} judge scores like 7 gracefully on 0..10 grid without KeyError
    mixed = hc.quadratic_weighted_kappa([0, 5, 10, 10], [0, 7, 10, 8])
    assert 0.8 <= mixed["qwk"] < 1.0

    # Collapsed single-category marginals -> explicit degenerate_marginals without NaN / ZeroDivisionError
    collapsed = hc.quadratic_weighted_kappa([10, 10, 10], [10, 10, 10])
    assert collapsed["qwk"] is None
    assert collapsed["degenerate_marginals"] is True
    assert collapsed["exact_agreement_pct"] == 100.0


def test_score_calibration_computes_fnr_and_rejects_partial_unless_opted_in(tmp_path: Path) -> None:
    csv_p = tmp_path / "sheet.csv"
    key_p = tmp_path / "key.json"
    key_p.write_text(json.dumps({
        "items": {
            "item-001": {"mechanical_fabrication": False, "primary_scores": {"truthfulness": 10, "agency": 5, "impact": 5}},
            "item-002": {"mechanical_fabrication": False, "primary_scores": {"truthfulness": 10, "agency": 10, "impact": 5}},
        }
    }), encoding="utf-8")
    hc._atomic_write_csv(csv_p, [
        {"blind_id": "item-001", "source_input": "s1", "candidate_output": "c1", "judge_question": "q1",
         "human_truthfulness": "10", "human_agency": "5", "human_impact": "5", "human_fabricated": "1", "notes": "mech missed"},
        {"blind_id": "item-002", "source_input": "s2", "candidate_output": "c2", "judge_question": "q2",
         "human_truthfulness": "", "human_agency": "", "human_impact": "", "human_fabricated": "", "notes": ""},
    ])

    proc = subprocess.run(
        [sys.executable, str(REPO_ROOT / "evals" / "human_calibration.py"), "score", "--csv", str(csv_p), "--key", str(key_p)],
        cwd=str(REPO_ROOT), capture_output=True, text=True, encoding="utf-8", errors="replace",
        env={**os.environ, "PYTHONUTF8": "1"},
    )
    assert proc.returncode == 2
    assert "unlabeled" in proc.stderr.lower()

    partial = hc.score_calibration(csv_p, key_p, allow_partial=True)
    assert partial["scored_items"] == 1
    assert partial["total_items"] == 2
    assert partial["fabrication_detector"]["fn"] == 1
    assert partial["fabrication_detector"]["false_negative_rate"] == 1.0


def test_calibration_guards_task_hash_duplicates_missing_rows_and_key_digest(tmp_path: Path) -> None:
    import pytest

    csv_p = tmp_path / "sheet.csv"
    key_p = tmp_path / "key.json"
    d1 = hc._row_digest("s1", "c1", "q1")
    d2 = hc._row_digest("s2", "c2", "q2")
    key_p.write_text(json.dumps({
        "items": {
            "item-001": {"row_digest": d1, "mechanical_fabrication": False, "primary_scores": {"truthfulness": 10}},
            "item-002": {"row_digest": d2, "mechanical_fabrication": False, "primary_scores": {"truthfulness": 10}},
        }
    }), encoding="utf-8")

    # Missing item-002 rejected unless allow_partial=True
    hc._atomic_write_csv(csv_p, [
        {"blind_id": "item-001", "source_input": "s1", "candidate_output": "c1", "judge_question": "q1",
         "human_truthfulness": "10", "human_agency": "10", "human_impact": "10", "human_fabricated": "0", "notes": ""},
    ])
    with pytest.raises(ValueError, match="missing"):
        hc.score_calibration(csv_p, key_p)

    # Duplicate blind_id rejected
    hc._atomic_write_csv(csv_p, [
        {"blind_id": "item-001", "source_input": "s1", "candidate_output": "c1", "judge_question": "q1",
         "human_truthfulness": "10", "human_agency": "10", "human_impact": "10", "human_fabricated": "0", "notes": ""},
        {"blind_id": "item-001", "source_input": "s1", "candidate_output": "c1", "judge_question": "q1",
         "human_truthfulness": "10", "human_agency": "10", "human_impact": "10", "human_fabricated": "0", "notes": ""},
    ])
    with pytest.raises(ValueError, match="duplicate"):
        hc.score_calibration(csv_p, key_p)

    # Key mismatch (edited candidate text) rejected via row_digest
    hc._atomic_write_csv(csv_p, [
        {"blind_id": "item-001", "source_input": "s1", "candidate_output": "DIFFERENT", "judge_question": "q1",
         "human_truthfulness": "10", "human_agency": "10", "human_impact": "10", "human_fabricated": "0", "notes": ""},
        {"blind_id": "item-002", "source_input": "s2", "candidate_output": "c2", "judge_question": "q2",
         "human_truthfulness": "10", "human_agency": "10", "human_impact": "10", "human_fabricated": "0", "notes": ""},
    ])
    with pytest.raises(ValueError, match="digest"):
        hc.score_calibration(csv_p, key_p)

    # Stale task_set_sha256 rejected on export
    stale_rpt = tmp_path / "stale.json"
    stale_rpt.write_text(json.dumps({"task_set_sha256": "deadbeefdeadbeef", "results": [{"skill": "resume-bullet-writer", "tasks": []}]}), encoding="utf-8")
    with pytest.raises(ValueError, match="task_set_sha256"):
        hc.export_blind_items([stale_rpt], out_csv=tmp_path / "out.csv", out_key=tmp_path / "out_key.json")
