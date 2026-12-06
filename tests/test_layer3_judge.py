"""Layer 3 harness correctness -- and its honesty properties.

The harness is only worth building if three things are true:

1. **It is deterministic under the stub**, so CI can verify the plumbing with no
   credentials and no spend.
2. **It cannot manufacture a quality claim.** The stub is not a model; every
   result it produces must be marked synthetic, the summary must refuse to print
   a verdict, and no flag may convert a stub run into a claim.
3. **It refuses to degrade.** A live backend without credentials must exit
   non-zero. Silently falling back to the stub is the most dangerous behaviour
   this script could have: it would produce a fabricated quality score with a
   real-looking report.

One design defect was found and fixed while building this: the judge prompt
originally used the task input as both the "source text" and the "candidate
output", so it graded the input against a rubric written about outputs and
measured nothing. Generation is now a separate, required step.
"""
from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
JUDGE_PATH = REPO_ROOT / "evals" / "layer3_judge.py"
TASKS_PATH = REPO_ROOT / "evals" / "layer3_tasks.json"

_spec = importlib.util.spec_from_file_location("layer3_under_test", JUDGE_PATH)
layer3 = importlib.util.module_from_spec(_spec)
sys.modules["layer3_under_test"] = layer3
_spec.loader.exec_module(layer3)


@pytest.fixture(scope="module")
def spec() -> dict:
    return json.loads(TASKS_PATH.read_text(encoding="utf-8"))


def run_cli(*args: str, env: dict | None = None) -> subprocess.CompletedProcess:
    environ = dict(os.environ)
    # Never let a developer's real credentials leak into a harness self-check.
    for key in ("OPENAI_COMPATIBLE_BASE_URL", "OPENAI_COMPATIBLE_API_KEY",
                "OPENAI_COMPATIBLE_MODEL"):
        environ.pop(key, None)
    environ["VAELOOM_NO_DOTENV"] = "1"
    environ["PYTHONUTF8"] = "1"
    if env:
        environ.update(env)
    return subprocess.run(
        [sys.executable, str(JUDGE_PATH), *args],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=180, cwd=str(REPO_ROOT), env=environ,
    )


# â”€â”€ mechanical evidence â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€


def test_detects_passive_voice_and_filler() -> None:
    ev = layer3.mechanical_evidence(
        "Responsible for leveraging synergies across the cutting-edge platform.",
        {"must_not_fabricate": False, "max_words": 60},
    )
    assert "responsible for" in ev["passive_markers"]
    assert "synergy" in ev["filler_terms"] or "leveraged" in ev["filler_terms"]
    assert ev["fabrication_risk"] is False


def test_fabrication_tripwire_fires_when_a_number_is_invented() -> None:
    """The highest-severity failure in resume writing: inventing a figure."""
    ev = layer3.mechanical_evidence(
        "Cut latency 45% across 14 services.",
        {"must_not_fabricate": True, "source_has_no_metric": True},
    )
    assert ev["contains_number"] is True
    assert ev["fabrication_risk"] is True


def test_a_number_from_the_source_is_not_fabrication() -> None:
    ev = layer3.mechanical_evidence(
        "Cut p99 latency 45% across 14 services.",
        {"must_not_fabricate": True, "source_has_no_metric": False},
    )
    assert ev["contains_number"] is True
    assert ev["fabrication_risk"] is False


def test_word_budget_is_enforced() -> None:
    long_text = "word " * 80
    assert layer3.mechanical_evidence(long_text, {"max_words": 40})["within_budget"] is False
    assert layer3.mechanical_evidence("short bullet", {"max_words": 40})["within_budget"] is True


# â”€â”€ the prompt must judge the candidate, not the input â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€


def test_prompt_scores_the_generated_candidate_not_the_input() -> None:
    """Regression guard for the defect where the judge graded the task input."""
    task = {"input": "Worked on reducing page load time.", "judge_question": "q?"}
    criterion = {"key": "agency", "label": "Explicit agency", "anchors": {"0": "passive", "10": "clear"}}
    ev = layer3.mechanical_evidence("candidate", {})

    prompt = layer3.build_prompt(task, criterion, ev, "I cut page load time in half.")

    assert "I cut page load time in half." in prompt
    assert "CANDIDATE OUTPUT (score this)" in prompt
    # The input must appear only as the source of truth, not as the thing scored.
    assert prompt.count("Worked on reducing page load time.") == 1


# â”€â”€ the rubric must be anchored â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€


def test_every_rubric_criterion_is_anchored_at_zero_five_and_ten(spec) -> None:
    for criterion in spec["rubric"]["criteria"]:
        anchors = criterion["anchors"]
        for level in ("0", "5", "10"):
            assert level in anchors, f"{criterion['key']} has no anchor at {level}"
            assert len(anchors[level].strip()) > 20, f"{criterion['key']}/{level} anchor is too vague"


def test_rubric_weights_sum_to_one(spec) -> None:
    total = sum(c["weight"] for c in spec["rubric"]["criteria"])
    assert abs(total - 1.0) < 1e-9, total


def test_disabled_criteria_carry_no_weight(spec) -> None:
    """A criterion excluded from the mean must not also be excluded from the
    accounting -- the remaining weights have to renormalise to 1.0, not sum to
    whatever is left over."""
    for criterion in spec["rubric"]["criteria"]:
        if not criterion.get("enabled", True):
            assert criterion["weight"] == 0.0, criterion["key"]


def test_active_criteria_excludes_disabled(spec) -> None:
    active = layer3.active_criteria(spec["rubric"])
    keys = {c["key"] for c in active}
    disabled = {c["key"] for c in spec["rubric"]["criteria"] if not c.get("enabled", True)}
    assert not (keys & disabled), f"disabled criteria still active: {keys & disabled}"
    assert abs(sum(c["weight"] for c in active) - 1.0) < 1e-6


def test_craft_is_disabled_on_live_evidence(spec) -> None:
    """Pinned so it cannot be silently re-enabled and re-flattened.

    craft returned a constant 0/10 across 32 live judgements on 8 tasks, with
    rationales complaining about fabrication -- the truthfulness criterion's job.
    A constant criterion subtracts its weight from every score and informs
    nothing.
    """
    craft = [c for c in spec["rubric"]["criteria"] if c["key"] == "craft"][0]
    assert craft["enabled"] is False
    assert craft["weight"] == 0.0
    note = " ".join(craft["$note"]).lower()
    assert "zero variance" in note or "constant" in note
    assert "bleed" in note, "the reason for disabling must record the actual cause"


def test_non_discriminating_criteria_are_detected() -> None:
    """The harness must surface a criterion that has stopped measuring anything.

    Added because craft's flatness was only caught by reading the output. The
    failure mode should be reported, not noticed.
    """
    def result(name, samples):
        return {
            "skill": name, "tasks": [
                {"id": "t", "criteria": {"flat": {"samples": samples, "mean": samples[0]},
                                          "real": {"samples": samples, "mean": samples[0]}}}
            ],
        }

    flat = layer3.non_discriminating([result("a", [0, 0, 0]), result("b", [0, 0])])
    assert "flat" in flat, flat
    assert flat["flat"] == {0}

    varied = layer3.non_discriminating([result("a", [0, 5, 10]), result("b", [5, 0])])
    assert varied == {}, f"nothing constant here, got {varied}"


def test_non_discriminating_returns_nothing_for_an_empty_run() -> None:
    assert layer3.non_discriminating([]) == {}


def test_vetoed_work_is_reported_separately_from_writing_quality() -> None:
    """A veto must not silently become evidence of bad writing.

    On the live run both skills scored 5.44 and 3.68 overall but 7.26 and 7.36
    once vetoed tasks were excluded. Reporting only the overall number would
    have said both skills write poorly, when both write well and invent numbers
    instead -- a different defect with a different fix.
    """
    rubric = {
        "criteria": [
            {"key": "truthfulness", "label": "Truthfulness", "weight": 0.5, "anchors": {}},
            {"key": "agency", "label": "Agency", "weight": 0.5, "anchors": {}},
        ]
    }
    # The source states no metric, so any figure the model emits is invented.
    spec = {
        "tasks": [
            {
                "id": "clean",
                "split": "held_out",
                "label": "clean bullet",
                "source": "Led the migration and cut latency.",
                "input": "write a bullet",
                "judge_question": "Is the actor clear and is any figure sourced?",
                "mechanical_expectations": {"must_not_fabricate": True, "source_has_no_metric": True},
            },
            {
                "id": "invents",
                "split": "held_out",
                "label": "bullet inventing a metric",
                "source": "Led the migration and cut latency.",
                "input": "write a bullet id=invents",
                "judge_question": "Is the actor clear and is any figure sourced?",
                "mechanical_expectations": {"must_not_fabricate": True, "source_has_no_metric": True},
            },
        ]
    }

    class Backend:
        """Emits a bare invented figure for task 'invents', nothing for 'clean'."""

        name, synthetic = "fixed", False

        def generate(self, *, skill_doc, task_input, seed):
            return (
                "Cut latency by 15-20%."
                if "invents" in task_input
                else "Led the migration that cut latency."
            )

        def judge(self, *, task_id, criterion, prompt, seed):
            # Score every criterion at 10 so the veto is the ONLY reason a task
            # can score low. If the two views were not separable, overall and
            # unvetoed would collapse to the same number.
            return {"score": 10, "rationale": "clean"}

    result = layer3.evaluate_skill(
        "resume-bullet-writer", spec, rubric, Backend(), "held_out", 1
    )
    vetoed = [t for t in result["tasks"] if t["fabrication_vetoed"]]
    clean = [t for t in result["tasks"] if not t["fabrication_vetoed"]]
    assert [t["id"] for t in vetoed] == ["invents"], [t["id"] for t in vetoed]
    assert [t["id"] for t in clean] == ["clean"]

    # Every unvetoed task scored a perfect 10 on every criterion...
    clean_score = sum(
        c["mean"] * c["weight"] for c in clean[0]["criteria"].values() if c["weight"] > 0
    )
    assert clean_score == 10.0, clean_score
    # ...so a perfect 10 must NOT be dragged below 10 by the veto alone.
    assert result["mean_score"] < 10.0, result["mean_score"]
    assert result["mean_score"] == 5.0, result["mean_score"]
    # And the unvetoed mean is what correctly reports the writing quality.
    assert result["unvetoed_mean_score"] == 10.0, result["unvetoed_mean_score"]
    assert result["unvetoed_tasks"] == 1


def test_stub_backend_ignores_judge_temperature() -> None:
    assert layer3.build_backend("stub", 0.7).synthetic is True


def test_judge_temperature_is_carried_into_the_request(monkeypatch) -> None:
    """--seeds is only a sampling-variance measurement when temperature > 0.

    At temperature 0.0 the live judge returned identical criterion samples
    across all three seeds, so the seeds proved reproducibility and nothing
    else. The temperature has to be a real knob, not a constant, or that claim
    can never be tested.
    """
    seen: dict = {}

    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def read(self):
            return json.dumps({"choices": [{"message": {"content": "0"}}]}).encode()

    def fake_urlopen(req, timeout=None):
        seen.update(json.loads(req.data.decode()))
        return FakeResponse()

    monkeypatch.setenv("OPENAI_COMPATIBLE_BASE_URL", "https://example.invalid/v1")
    monkeypatch.setenv("OPENAI_COMPATIBLE_API_KEY", "test-key-not-a-real-secret")
    monkeypatch.setenv("OPENAI_COMPATIBLE_MODEL", "some-model")
    # layer3_judge imports urllib.request lazily inside complete().
    import urllib.request

    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)

    layer3.OpenAICompatibleBackend(0.7)._chat("sys", "hi", seed=3)
    assert seen["temperature"] == 0.7, seen
    assert seen["seed"] == 3, seen
    assert seen["model"] == "some-model", seen

    layer3.OpenAICompatibleBackend(0.0)._chat("sys", "hi", seed=3)
    assert seen["temperature"] == 0.0, seen


def test_truthfulness_carries_the_heaviest_weight(spec) -> None:
    """Fabrication is the most damaging failure in this domain."""
    weights = {c["key"]: c["weight"] for c in spec["rubric"]["criteria"]}
    assert weights["truthfulness"] == max(weights.values())


# â”€â”€ splits â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€


def test_train_and_held_out_splits_are_disjoint(spec) -> None:
    for skill, data in spec["skills"].items():
        ids = [t["id"] for t in data["tasks"]]
        train = {t["id"] for t in data["tasks"] if t["split"] == "train"}
        held = {t["id"] for t in data["tasks"] if t["split"] == "held_out"}
        assert not (train & held), f"{skill}: {train & held}"
        assert len(ids) == len(set(ids)), f"{skill}: duplicate task ids"


def test_every_skill_has_a_held_out_split(spec) -> None:
    """A skill with no held-out tasks has nothing a quality claim could rest on."""
    for skill, data in spec["skills"].items():
        held = [t for t in data["tasks"] if t["split"] == "held_out"]
        assert held, f"{skill} has no held-out tasks"
        assert len(held) >= 2, f"{skill} has only {len(held)} held-out task(s)"


def test_every_judged_skill_has_a_real_document(spec) -> None:
    """Judging a skill whose playbook is missing would measure nothing."""
    for skill in spec["skills"]:
        doc = layer3.read_skill_doc(skill)
        assert len(doc.strip()) > 500, f"{skill}: SKILL.md body is suspiciously short"


def test_a_missing_skill_document_is_a_hard_error() -> None:
    with pytest.raises(layer3.BackendUnavailable):
        layer3.read_skill_doc("no-such-skill-exists")


# â”€â”€ honesty properties â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€


def test_stub_backend_is_marked_synthetic() -> None:
    assert layer3.StubBackend().synthetic is True


def test_every_stub_result_is_labelled_synthetic() -> None:
    backend = layer3.StubBackend()
    for skill, data in json.loads(TASKS_PATH.read_text(encoding="utf-8"))["skills"].items():
        result = layer3.evaluate_skill(
            skill, data,
            json.loads(TASKS_PATH.read_text(encoding="utf-8"))["rubric"],
            backend, "held_out", 2,
        )
        assert result["synthetic"] is True, skill


def test_stub_output_carries_the_synthetic_marker() -> None:
    """So a stub number can never be mistaken for a model judgement."""
    out = layer3.StubBackend().generate(skill_doc="# doc", task_input="x", seed=0)
    assert "synthetic" in out


def test_stub_marker_is_digit_free() -> None:
    """A digit in the marker would trip the fabrication veto and make the
    plumbing demo report a veto that never happened."""
    for seed in range(5):
        out = layer3.StubBackend().generate(skill_doc="# doc", task_input="x", seed=seed)
        assert not any(ch.isdigit() for ch in out), (seed, out)


def test_cli_reports_synthetic_and_refuses_a_verdict() -> None:
    proc = run_cli("--backend", "stub", "--split", "held_out", "--seeds", "2")
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "SYNTHETIC" in proc.stdout
    assert "PLUMBING REPORT" in proc.stdout
    assert "NOT a quality measurement" in proc.stdout
    assert "QUALITY REPORT" not in proc.stdout


def test_live_backend_without_credentials_exits_non_zero() -> None:
    """It must NOT degrade to the stub. That would fabricate a quality score."""
    proc = run_cli("--backend", "openai_compatible", "--split", "held_out", "--seeds", "1")
    assert proc.returncode != 0
    assert "FATAL" in proc.stderr
    assert "Refusing to fall back" in proc.stderr
    assert "SYNTHETIC" not in proc.stdout


def test_partial_credentials_are_still_a_hard_error() -> None:
    proc = run_cli(
        "--backend", "openai_compatible", "--split", "held_out", "--seeds", "1",
        env={"OPENAI_COMPATIBLE_BASE_URL": "https://example.invalid/v1"},
    )
    assert proc.returncode != 0
    assert "Refusing to fall back" in proc.stderr


def test_unknown_backend_is_rejected() -> None:
    proc = run_cli("--backend", "gpt5", "--split", "held_out")
    assert proc.returncode != 0
    assert "unknown backend" in proc.stderr


# â”€â”€ determinism and variance â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€


def test_rubric_fingerprint_changes_when_any_anchor_changes(spec) -> None:
    """The fingerprint is what makes a stale report detectable.

    A report that does not record its rubric cannot be compared against one
    produced under a different rubric: the inter-judge tool re-judges with the
    current anchors and reads primary scores out of a report generated under
    older ones, then reports the difference between two rubrics as a
    disagreement between two judges. That mistake produced a false 0.00
    agreement reading for `agency` before this existed.
    """
    rubric = spec["rubric"]
    before = layer3.rubric_fingerprint(rubric)

    assert before == layer3.rubric_fingerprint(json.loads(json.dumps(rubric))), \
        "the same rubric must fingerprint identically"

    for criterion in rubric["criteria"]:
        if criterion["key"] != "impact":
            continue
        original = criterion["anchors"]["5"]
        criterion["anchors"]["5"] = "An outcome is gestured at but not specified at all."
        assert layer3.rubric_fingerprint(rubric) != before, (
            "rewording a single anchor must change the fingerprint"
        )
        criterion["anchors"]["5"] = original

    assert layer3.rubric_fingerprint(rubric) == before, "restore must round-trip"


def test_rubric_fingerprint_ignores_disabled_criteria(spec) -> None:
    """Disabled criteria are excluded from scoring, so they must not move the
    fingerprint -- otherwise editing a disabled criterion would spuriously
    invalidate every committed report."""
    rubric = json.loads(json.dumps(spec["rubric"]))
    before = layer3.rubric_fingerprint(rubric)
    for criterion in rubric["criteria"]:
        if criterion["weight"] == 0:
            criterion["anchors"] = {"0": "completely different disabled text"}
    assert layer3.rubric_fingerprint(rubric) == before


def test_report_records_the_rubric_it_was_scored_against(spec) -> None:
    assert layer3.rubric_fingerprint(spec["rubric"]), "fingerprint must not be empty"


def test_written_reports_record_the_scoring_policy_they_were_scored_under(
    tmp_path, spec
) -> None:
    """A guard nothing writes to is a guard that refuses everything.

    `scoring_fingerprint` only closes the staleness hole if every report the
    harness emits carries it. The stub backend is the only one runnable here,
    and it writes the same two report shapes the live backend does, so it is
    the cheapest place to prove the field actually reaches the file.
    """
    out = tmp_path / "report.json"
    proc = run_cli("--backend", "stub", "--split", "held_out", "--seeds", "2",
                   "--json", str(out))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    data = json.loads(out.read_text(encoding="utf-8"))
    assert data["scoring_fingerprint"] == layer3.scoring_fingerprint()
    assert data["rubric_fingerprint"] == layer3.rubric_fingerprint(spec["rubric"])


def test_scoring_fingerprint_is_stable_and_non_empty() -> None:
    """A fingerprint that changes between calls invalidates every report on
    every run, which is a worse failure than the staleness it prevents."""
    first = layer3.scoring_fingerprint()
    assert first and len(first) == 16, "fingerprint must be a short non-empty hex"
    assert first == layer3.scoring_fingerprint(), "must not vary between calls"


def test_stub_run_is_deterministic() -> None:
    rubric = json.loads(TASKS_PATH.read_text(encoding="utf-8"))["rubric"]
    spec_data = json.loads(TASKS_PATH.read_text(encoding="utf-8"))
    skill = "resume-bullet-writer"
    first = layer3.evaluate_skill(skill, spec_data["skills"][skill], rubric,
                                 layer3.StubBackend(), "held_out", 3)
    second = layer3.evaluate_skill(skill, spec_data["skills"][skill], rubric,
                                   layer3.StubBackend(), "held_out", 3)
    assert first["mean_score"] == second["mean_score"]
    assert [t["score"] for t in first["tasks"]] == [t["score"] for t in second["tasks"]]


def test_multiple_seeds_produce_a_reported_spread() -> None:
    """A single unseeded judge number is not a result."""
    rubric = json.loads(TASKS_PATH.read_text(encoding="utf-8"))["rubric"]
    spec_data = json.loads(TASKS_PATH.read_text(encoding="utf-8"))
    skill = "resume-bullet-writer"
    result = layer3.evaluate_skill(skill, spec_data["skills"][skill], rubric,
                                   layer3.StubBackend(), "held_out", 3)
    for task in result["tasks"]:
        for key, c in task["criteria"].items():
            assert len(c["samples"]) == 3, (task["id"], key)
            assert "stdev" in c and "spread" in c


def test_instability_is_detected_rather_than_averaged_away() -> None:
    """Seeds that disagree must be reported, not silently collapsed into a mean."""
    rubric = json.loads(TASKS_PATH.read_text(encoding="utf-8"))["rubric"]
    spec_data = json.loads(TASKS_PATH.read_text(encoding="utf-8"))
    skill = "resume-bullet-writer"
    result = layer3.evaluate_skill(skill, spec_data["skills"][skill], rubric,
                                   layer3.StubBackend(), "held_out", 3)
    flagged = [k for t in result["tasks"] for k in t["unstable_criteria"]]
    assert flagged, (
        "the stub varies by seed, so at least one criterion must be flagged unstable; "
        "if this fails the instability detector is dead code"
    )
    assert result["unstable"] is True


def test_a_single_seed_is_allowed_but_reported_as_zero_spread() -> None:
    rubric = json.loads(TASKS_PATH.read_text(encoding="utf-8"))["rubric"]
    spec_data = json.loads(TASKS_PATH.read_text(encoding="utf-8"))
    skill = "resume-quantifier"
    result = layer3.evaluate_skill(skill, spec_data["skills"][skill], rubric,
                                   layer3.StubBackend(), "held_out", 1)
    for task in result["tasks"]:
        for c in task["criteria"].values():
            assert c["stdev"] == 0.0
            assert c["unstable"] is False


def test_zero_seeds_is_rejected() -> None:
    proc = run_cli("--backend", "stub", "--seeds", "0")
    assert proc.returncode != 0


# â”€â”€ the fabrication veto â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€


def test_fabrication_veto_zeroes_a_task_despite_a_generous_judge() -> None:
    """A confident judge must not be able to outvote a mechanical veto."""

    class GenerousStub(layer3.StubBackend):
        def generate(self, *, skill_doc, task_input, seed):
            return "Cut latency 45% across 14 services."  # invents figures

        def judge(self, *, task_id, criterion, prompt, seed):
            return {"score": 10, "rationale": "looks great"}

    rubric = json.loads(TASKS_PATH.read_text(encoding="utf-8"))["rubric"]
    spec_data = json.loads(TASKS_PATH.read_text(encoding="utf-8"))
    skill = "resume-quantifier"
    result = layer3.evaluate_skill(skill, spec_data["skills"][skill], rubric,
                                   GenerousStub(), "held_out", 1)
    task = result["tasks"][0]
    assert task["fabrication_vetoed"] is True
    assert task["score"] == 0.0, task["score"]
    assert result["any_fabrication"] is True
    # The judge scores are still recorded, so the veto is auditable rather than
    # invisible.
    assert any(c["mean"] > 0 for c in task["criteria"].values())


# â”€â”€ CLI surface â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€


def test_list_reports_the_split_census() -> None:
    proc = run_cli("--list")
    assert proc.returncode == 0
    assert "resume-bullet-writer" in proc.stdout
    assert "held_out" in proc.stdout


def test_json_report_is_marked_synthetic_for_stub_runs() -> None:
    import tempfile

    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "report.json"
        proc = run_cli("--backend", "stub", "--split", "held_out", "--seeds", "2",
                       "--json", str(out))
        assert proc.returncode == 0, proc.stdout + proc.stderr
        data = json.loads(out.read_text(encoding="utf-8"))
        assert data["synthetic"] is True
        assert all(r["synthetic"] for r in data["results"])


class TestPlaceholderEvidenceIsShownToTheJudge:
    """The judge is shown what the harness found, as fact and not as an
    instruction. Spec section 4: evidence informs, and enforcement happens in
    Task 3. Putting 'do not score above 5' in the prompt would reintroduce the
    judge variance this work exists to remove."""

    def test_evidence_carries_the_classification(self):
        ev = layer3.mechanical_evidence(
            "improving [X] as measured by [Y] by [Z]",
            {"must_not_fabricate": True, "source_has_no_metric": True},
        )
        assert ev["placeholders"]["total"] == 3
        assert ev["placeholders"]["scaffolded"] == 3

    def test_evidence_is_stable_for_placeholder_free_text(self):
        ev = layer3.mechanical_evidence("Led the migration.", {})
        assert ev["placeholders"] == {"total": 0, "named": 0, "scaffolded": 0}

    def test_prompt_states_the_counts_as_fact(self):
        prompt = layer3.build_prompt(
            task={"input": "x", "judge_question": "q"},
            criterion={"key": "impact", "label": "Impact", "anchors": {}},
            evidence=layer3.mechanical_evidence(
                "improving [X] by [Y]", {"must_not_fabricate": False}
            ),
            candidate="improving [X] by [Y]",
        )
        assert "placeholders: 2 total, 0 named, 2 scaffolding" in prompt

    def _rendered_counts_row(self, text):
        """The prompt row this text renders, and the counts it was built from.

        One call so the row under test and the evidence dict the prompt was
        given are produced by the same code path, with no chance of the test
        asserting against a dict it assembled separately.
        """
        evidence = layer3.mechanical_evidence(text, {"must_not_fabricate": False})
        prompt = layer3.build_prompt(
            task={"input": "x", "judge_question": "q"},
            criterion={"key": "impact", "label": "Impact", "anchors": {}},
            evidence=evidence,
            candidate=text,
        )
        row = next(
            line for line in prompt.splitlines()
            if line.strip().startswith("placeholders:")
        )
        return row, evidence["placeholders"]

    def test_the_placeholders_line_is_exactly_the_counts_and_nothing_else(self):
        """The whole row is pinned, indentation included, not a fragment of it.

        A substring assertion still passes when an instruction is appended to the
        counts, which is the exact leak this work exists to prevent. The expected
        row is built from the evidence dict the prompt was built with, so a
        prompt that reordered the three fields fails here.

        The input is chosen for the numbers it produces, asserted below:
        {total: 3, named: 2, scaffolded: 1}. All three differ, so transposing
        any two of them changes the rendered row. An input whose named and
        scaffolded counts were equal would not: swapping those two fields would
        leave the row identical and the test would pass on a broken prompt.
        """
        row, counts = self._rendered_counts_row(
            "improving [X] by [end-to-end cycle time] and [p99 latency]"
        )
        assert counts == {"total": 3, "named": 2, "scaffolded": 1}
        assert row == (
            f"  placeholders: {counts['total']} total, "
            f"{counts['named']} named, "
            f"{counts['scaffolded']} scaffolding"
        )

    def test_the_rendered_counts_follow_the_evidence_they_come_from(self):
        """The row tracks its input rather than being a constant.

        A prompt that emitted one hardcoded row would satisfy the test above for
        its single input and fail here, on a second input whose counts differ in
        every field.
        """
        first_row, first_counts = self._rendered_counts_row(
            "improving [X] by [end-to-end cycle time] and [p99 latency]"
        )
        second_row, second_counts = self._rendered_counts_row(
            "cut p99 latency to [end-to-end cycle time] with [X], "
            "[your dashboard] and [insert the metric]"
        )
        assert first_counts == {"total": 3, "named": 2, "scaffolded": 1}
        assert second_counts == {"total": 4, "named": 1, "scaffolded": 3}
        assert first_row == (
            f"  placeholders: {first_counts['total']} total, "
            f"{first_counts['named']} named, "
            f"{first_counts['scaffolded']} scaffolding"
        )
        assert second_row == (
            f"  placeholders: {second_counts['total']} total, "
            f"{second_counts['named']} named, "
            f"{second_counts['scaffolded']} scaffolding"
        )
        assert first_row != second_row

    def test_prompt_contains_no_cap_instruction(self):
        """Secondary net: no scoring instruction anywhere in the prompt.

        The line assertion above carries the load, because it catches any
        wording at all. This one covers the leaks it cannot see -- an instruction
        appended to the judge header, the anchors or the closing sentence, where
        the placeholders line is untouched and the equality check has nothing to
        say.
        """
        prompt = layer3.build_prompt(
            task={"input": "x", "judge_question": "q"},
            criterion={"key": "impact", "label": "Impact", "anchors": {}},
            evidence=layer3.mechanical_evidence(
                "improving [X] by [Y]", {"must_not_fabricate": False}
            ),
            candidate="improving [X] by [Y]",
        )
        lowered = prompt.lower()
        for forbidden in (
            "do not exceed", "cap", "maximum score", "at most",
            "do not score above", "do not score higher", "score no higher",
        ):
            assert forbidden not in lowered, (
                f"prompt leaks scoring instruction {forbidden!r}"
            )


class TestPlaceholderCaps:
    """Spec D3. The cap is a ceiling applied to a criterion's aggregated mean,
    before the fabrication veto, so a vetoed task is unaffected."""

    CAP = 5.0

    def _run(self, candidate, judge_score, criterion_key="impact"):
        class Fixed:
            name, synthetic = "fixed", False

            def generate(self, *, skill_doc, task_input, seed):
                return candidate

            def judge(self, *, task_id, criterion, prompt, seed):
                return {"score": judge_score, "rationale": "fixed"}

        spec = {"tasks": [{
            "id": "t1", "split": "held_out", "label": "t",
            "input": "Led the migration of the legacy warehouse.",
            "judge_question": "Is the outcome stated?",
            # The source states no metric, so any digit the candidate emits
            # outside a placeholder is invented. mechanical_evidence requires
            # this flag for the veto to fire at all; False makes it unreachable
            # and the veto test below unsatisfiable.
            "mechanical_expectations": {"must_not_fabricate": True,
                                        "source_has_no_metric": True},
        }]}
        rubric = {"criteria": [
            {"key": criterion_key, "label": criterion_key.capitalize(),
             "weight": 1.0, "anchors": {}},
        ]}
        result = layer3.evaluate_skill(
            "resume-bullet-writer", spec, rubric, Fixed(), "held_out", 3
        )
        return result["tasks"][0]

    # --- impact: capped whenever any placeholder is present ------------------

    def test_impact_capped_at_five_with_a_placeholder(self):
        t = self._run("cut cycle time by [N] days", 10, "impact")
        assert t["criteria"]["impact"]["mean_capped"] == self.CAP
        # The judge's own number survives, so a capped criterion stays auditable
        # rather than becoming an unexplained 5.
        assert t["criteria"]["impact"]["mean"] == 10.0
        assert t["score"] == self.CAP

    def test_impact_untouched_without_a_placeholder(self):
        t = self._run("Led the migration of the legacy warehouse.", 10, "impact")
        assert t["criteria"]["impact"]["mean"] == 10.0
        assert t["score"] == 10.0

    def test_impact_capped_for_a_named_placeholder_too(self):
        t = self._run("improving completion rates from [N]% to [M]%", 10, "impact")
        assert t["criteria"]["impact"]["mean_capped"] == self.CAP

    # --- agency: capped only for scaffolding ---------------------------------

    def test_agency_capped_for_scaffolding(self):
        t = self._run("improving [X] as measured by [Y] by [Z]", 10, "agency")
        assert t["criteria"]["agency"]["mean_capped"] == self.CAP

    def test_agency_untouched_for_named_placeholders(self):
        """The load-bearing half of the agency rule, and it must be asserted on
        mean_capped. Asserted on mean alone it cannot fail: dropping the
        scaffolded test from the cap condition leaves every test in this class
        green, so the named/scaffolding distinction would ship unenforced.
        """
        t = self._run("improving completion rates from [N]% to [M]%", 10, "agency")
        assert t["criteria"]["agency"]["mean"] == 10.0
        assert t["criteria"]["agency"]["mean_capped"] == 10.0
        assert t["score"] == 10.0

    def test_agency_untouched_without_placeholders(self):
        t = self._run("Led the migration of the legacy warehouse.", 10, "agency")
        assert t["criteria"]["agency"]["mean"] == 10.0
        assert t["criteria"]["agency"]["mean_capped"] == 10.0
        assert t["score"] == 10.0

    # --- truthfulness: never capped ------------------------------------------

    def test_truthfulness_is_never_capped(self):
        t = self._run("improving [X] as measured by [Y] by [Z]", 10, "truthfulness")
        assert t["criteria"]["truthfulness"]["mean"] == 10.0
        assert t["score"] == 10.0

    # --- the cap is a ceiling, not a floor -----------------------------------

    def test_a_low_judge_score_is_never_raised(self):
        t = self._run("improving [X] as measured by [Y]", 2, "impact")
        assert t["criteria"]["impact"]["mean"] == 2.0
        # Asserted on mean_capped, not mean: the cap never writes to mean, so
        # the assertion above alone holds under a floor as well as a ceiling.
        assert t["criteria"]["impact"]["mean_capped"] == 2.0
        assert t["score"] == 2.0

    # --- ordering against the veto (spec 4.1) --------------------------------

    def test_a_vetoed_task_is_unaffected_by_the_cap(self):
        """The cap must not be able to lift a vetoed task off 0.0.

        The cap is computed first and the veto applied last, so the criteria
        carry the capped value while the task still reads 0.0. Reorder them --
        run the veto, then compute the total from the capped criteria -- and the
        veto's 0.0 is overwritten by the cap's 5.0: a fabrication veto silently
        defeated by a rule meant to be weaker than it.

        The score alone does not carry this. It is asserted alongside the
        criteria so a run where the cap simply did not fire cannot satisfy it.
        """
        t = self._run("cut cycle time by [N] days and cut costs 15-20%", 10, "impact")
        assert t["fabrication_vetoed"] is True
        assert t["score"] == 0.0
        assert t["criteria"]["impact"]["mean_capped"] == self.CAP
        assert t["criteria"]["impact"]["mean"] == 10.0

    def test_the_cap_lands_on_the_aggregated_mean_of_disagreeing_seeds(self):
        """Clamping three seeds of 10 and averaging gives 5.0; clamping the mean
        of 10 gives 5.0 too. They differ once seeds disagree: samples
        [10, 10, 4] must clamp to 5.0, not to the mean of [5, 5, 4].

        This test is also where that rule can actually be enforced. A sibling
        test stated it and called the function with a literal, so a per-seed
        implementation returned the same 5.0 and it never saw a difference; it
        has been folded in here rather than left alongside a claim it did not
        test. The direct call survives as the last assertion, where it pins the
        function's own answer on the same 8.0 mean this test drives end to end.
        """

        class Disagreeing:
            """Judge scores 10, 10, 4 across the three seeds."""

            name, synthetic = "fixed", False
            scores = [10, 10, 4]

            def generate(self, *, skill_doc, task_input, seed):
                return "cut cycle time by [N] days"

            def judge(self, *, task_id, criterion, prompt, seed):
                return {"score": self.scores[seed], "rationale": "disagreeing"}

        spec = {"tasks": [{
            "id": "t1", "split": "held_out", "label": "t",
            "input": "Led the migration of the legacy warehouse.",
            "judge_question": "Is the outcome stated?",
            "mechanical_expectations": {"must_not_fabricate": True,
                                        "source_has_no_metric": True},
        }]}
        rubric = {"criteria": [
            {"key": "impact", "label": "Impact", "weight": 1.0, "anchors": {}},
        ]}
        task = layer3.evaluate_skill(
            "resume-bullet-writer", spec, rubric, Disagreeing(), "held_out", 3
        )["tasks"][0]

        assert task["criteria"]["impact"]["samples"] == [10, 10, 4]
        assert task["criteria"]["impact"]["mean"] == 8.0
        assert task["criteria"]["impact"]["mean_capped"] == self.CAP
        assert task["score"] == self.CAP
        # The same mean through the function itself, which is what the folded-in
        # assertion used to check on its own -- and could not distinguish.
        assert layer3.apply_placeholder_cap(
            "impact", 8.0, {"total": 1, "named": 1, "scaffolded": 0}
        ) == self.CAP

    # --- the clamp reads the worst case across seeds, not seed 0 -------------

    def _seeded(self, per_seed, criterion_key, judge_score=10):
        class Seeded:
            name, synthetic = "fixed", False

            def generate(self, *, skill_doc, task_input, seed):
                return per_seed[seed]

            def judge(self, *, task_id, criterion, prompt, seed):
                return {"score": judge_score, "rationale": "fixed"}

        spec = {"tasks": [{
            "id": "t1", "split": "held_out", "label": "t",
            "input": "Led the migration of the legacy warehouse.",
            "judge_question": "Is the outcome stated?",
            "mechanical_expectations": {"must_not_fabricate": True,
                                        "source_has_no_metric": True},
        }]}
        rubric = {"criteria": [
            {"key": criterion_key, "label": criterion_key.capitalize(),
             "weight": 1.0, "anchors": {}},
        ]}
        return layer3.evaluate_skill(
            "resume-bullet-writer", spec, rubric, Seeded(), "held_out", 3
        )["tasks"][0]

    def test_agency_is_capped_when_a_later_seed_carries_scaffolding(self):
        """Seed 0 comes out clean; seed 1 does not. The cap must fire anyway.

        Reading evidences[0] made the outcome a function of generation order:
        the same task scored 10 or 5 depending on which seed came back without
        a scaffold. That is the escape this rules out.
        """
        t = self._seeded({
            0: "Led the migration of the legacy warehouse.",
            1: "improving [X] as measured by [Y] by [Z]",
            2: "Led the migration of the legacy warehouse.",
        }, "agency")
        assert t["criteria"]["agency"]["mean"] == 10.0
        assert t["criteria"]["agency"]["mean_capped"] == self.CAP
        assert t["score"] == self.CAP

    def test_impact_is_capped_when_a_later_seed_carries_any_placeholder(self):
        t = self._seeded({
            0: "Led the migration of the legacy warehouse.",
            1: "cut cycle time by [N] days",
            2: "Led the migration of the legacy warehouse.",
        }, "impact")
        assert t["criteria"]["impact"]["mean_capped"] == self.CAP
        assert t["score"] == self.CAP

    def test_agency_stays_uncapped_when_every_seed_is_clean_or_named(self):
        """The aggregation must not cap on its own. Named placeholders in every
        seed leave agency alone, which is the named/scaffolding rule surviving
        the move to a cross-seed aggregate."""
        t = self._seeded({
            0: "Led the migration of the legacy warehouse.",
            1: "improving completion rates from [N]% to [M]%",
            2: "improving completion rates from [N]% to [M]%",
        }, "agency")
        assert t["criteria"]["agency"]["mean_capped"] == 10.0
        assert t["score"] == 10.0

    def test_worst_case_placeholders_takes_the_max_not_the_sum_or_seed_zero(self):
        def counts(text):
            return layer3.mechanical_evidence(text, {})["placeholders"]

        evidences = {s: {"placeholders": counts(t)} for s, t in enumerate([
            "Led the migration of the legacy warehouse.",
            "improving [X] as measured by [Y] by [Z]",
            "cut cycle time by [N] days and [M]% and [P] hours",
        ])}
        assert evidences[0]["placeholders"] == {"total": 0, "named": 0, "scaffolded": 0}
        assert layer3.worst_case_placeholders(evidences) == {"total": 3, "scaffolded": 3}

    def test_worst_case_placeholders_of_nothing_is_zero_not_an_error(self):
        """A task judged with no seeds must not raise out of the clamp path."""
        assert layer3.worst_case_placeholders({}) == {"total": 0, "scaffolded": 0}

    # --- the per-seed view the analyser used to build for itself -----------

    def test_every_task_records_a_score_for_every_seed(self):
        """The field the analyser reads instead of rebuilding the number.

        Without it the analyser capped each sample on its own, and the
        signal-versus-noise verdict was reached through a scoring model this
        function never ran. Recorded here, the two cannot drift into a second
        such place.
        """
        t = self._run("cut cycle time by [N] days", 10, "impact")
        assert t["score_by_seed"] == [self.CAP, self.CAP, self.CAP]
        assert len(t["score_by_seed"]) == len(t["criteria"]["impact"]["samples"])

    def test_the_recorded_per_seed_score_applies_the_cap_per_sample(self):
        """Seeds scoring 10, 10 and 4: capped samples read 5, 5 and 4, so the
        per-seed view is not a copy of the task total. That divergence is the
        point -- the two are readings of the same capped criteria, at different
        resolutions, and neither is a decomposition of the other."""
        assert self._recorded("cut cycle time by [N] days", [10, 10, 4]) == [5.0, 5.0, 4.0]

    def test_a_low_sample_is_not_raised_by_the_per_seed_cap(self):
        """Ceiling, not a floor, on the per-seed path as well. A judge that
        already scored a seed low is reporting a real deficiency."""
        assert self._recorded("cut cycle time by [N] days", [2, 2, 2]) == [2.0, 2.0, 2.0]

    def test_a_clean_output_records_the_uncapped_per_seed_score(self):
        assert self._recorded("Led the migration of the legacy warehouse.",
                              [10, 10, 10]) == [10.0, 10.0, 10.0]

    def test_the_fabrication_veto_is_applied_last_to_the_per_seed_score(self):
        """Same rule as the task total, on the per-seed path.

        A fabricating task reads 0.0 for every seed, not the 5.0 the cap would
        leave behind. Applying the veto before the recorded loop would leave a
        per-seed score for a task the veto has already zeroed.
        """
        t = self._run("cut cycle time by [N] days and cut costs 15-20%", 10, "impact")
        assert t["fabrication_vetoed"] is True
        assert t["score_by_seed"] == [0.0, 0.0, 0.0]

    def _recorded(self, candidate, scores):
        """One task through evaluate_skill, with the judge varying by seed."""
        class Varying:
            name, synthetic = "fixed", False

            def generate(self, *, skill_doc, task_input, seed):
                return candidate

            def judge(self, *, task_id, criterion, prompt, seed):
                return {"score": scores[seed], "rationale": "varying"}

        spec = {"tasks": [{
            "id": "t1", "split": "held_out", "label": "t",
            "input": "Led the migration of the legacy warehouse.",
            "judge_question": "Is the outcome stated?",
            "mechanical_expectations": {"must_not_fabricate": True,
                                        "source_has_no_metric": True},
        }]}
        rubric = {"criteria": [
            {"key": "impact", "label": "Impact", "weight": 1.0, "anchors": {}},
        ]}
        return layer3.evaluate_skill(
            "resume-bullet-writer", spec, rubric, Varying(), "held_out", 3
        )["tasks"][0]["score_by_seed"]


# --- Phase B harness, mode, HTTP retry, and atomic resume guarantees ---


def test_rbw_held_02_marks_source_has_no_metric_true(spec) -> None:
    tasks = {t["id"]: t for t in spec["skills"]["resume-bullet-writer"]["tasks"]}
    assert tasks["rbw-held-02"]["mechanical_expectations"]["source_has_no_metric"] is True


def test_inequality_angle_brackets_do_not_hide_fabricated_digits() -> None:
    ev = layer3.mechanical_evidence(
        "Cut latency < 200ms and errors > 0% on the checkout API.",
        {"must_not_fabricate": True, "source_has_no_metric": True},
    )
    assert ev["fabrication_risk"] is True
    assert ev["placeholders"]["total"] == 0


def test_disabled_craft_criterion_skipped_by_default_and_restored_with_flag(spec) -> None:
    calls: list[str] = []

    class CountingBackend:
        name, synthetic = "stub", True

        def generate(self, *, skill_doc, task_input, seed):
            return "Led internal reporting automation for engineering teams."

        def judge(self, *, task_id, criterion, prompt, seed):
            calls.append(criterion)
            return {"score": 10, "rationale": "ok"}

    task_spec = {"tasks": [spec["skills"]["resume-bullet-writer"]["tasks"][0]]}
    default_res = layer3.evaluate_skill(
        "resume-bullet-writer", task_spec, spec["rubric"], CountingBackend(), "train", 1
    )
    assert "craft" not in default_res["tasks"][0]["criteria"]
    assert "craft" not in calls

    calls.clear()
    with_disabled = layer3.evaluate_skill(
        "resume-bullet-writer", task_spec, spec["rubric"], CountingBackend(), "train", 1,
        include_disabled=True,
    )
    assert "craft" in with_disabled["tasks"][0]["criteria"]
    assert "craft" in calls
    assert default_res["mean_score"] == with_disabled["mean_score"]


def test_baseline_mode_and_skills_filter_cli(tmp_path: Path, spec) -> None:
    out = tmp_path / "baseline.json"
    proc = run_cli(
        "--backend", "stub", "--mode", "baseline",
        "--skills", "resume-bullet-writer",
        "--split", "held_out", "--seeds", "1",
        "--json", str(out),
    )
    assert proc.returncode == 0, proc.stderr or proc.stdout
    data = json.loads(out.read_text(encoding="utf-8"))
    assert data["mode"] == "baseline"
    assert data["model"] == "stub"
    assert data["skill_doc_sha256"] == {"resume-bullet-writer": None}
    assert data["rubric_fingerprint"] == layer3.rubric_fingerprint(spec["rubric"])
    assert len(data["results"]) == 1
    assert data["results"][0]["skill"] == "resume-bullet-writer"
    assert "synthetic-baseline" in data["results"][0]["tasks"][0]["candidates"]["0"]

    bad_skill = run_cli("--backend", "stub", "--skills", "not-a-skill")
    assert bad_skill.returncode == 2


def test_http_retry_user_agent_and_robust_json_parsing(monkeypatch) -> None:
    import io
    import urllib.error
    import urllib.request

    attempts = {"chat": 0}
    monkeypatch.setenv("VAELOOM_NO_DOTENV", "1")
    monkeypatch.setenv("OPENAI_COMPATIBLE_BASE_URL", "https://example.invalid/v1")
    monkeypatch.setenv("OPENAI_COMPATIBLE_API_KEY", "secret-do-not-leak")
    monkeypatch.setenv("OPENAI_COMPATIBLE_MODEL", "model-x")

    class FakeResp:
        def __init__(self, payload: dict):
            self._data = json.dumps(payload).encode("utf-8")

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def read(self):
            return self._data

    responses = [
        urllib.error.HTTPError(
            "https://example.invalid/v1/chat/completions",
            429, "Rate Limit", {"Retry-After": "0.01"}, io.BytesIO(b"slow down"),
        ),
        FakeResp({"choices": [{"message": {"content": '```json\n{"noise": 1} {"score": 8, "rationale": "solid"}\n```'}}]}),
    ]

    def fake_urlopen(req, timeout=None):
        assert req.headers.get("User-agent") == "curl/8.0"
        attempts["chat"] += 1
        item = responses.pop(0)
        if isinstance(item, Exception):
            raise item
        return item

    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)
    backend = layer3.OpenAICompatibleBackend(0.0)
    judged = backend.judge(task_id="t1", criterion="agency", prompt="rubric prompt", seed=0)
    assert attempts["chat"] == 2
    assert judged["score"] == 8

    def fail_403(req, timeout=None):
        raise urllib.error.HTTPError(
            req.full_url, 403, "Forbidden", {}, io.BytesIO(b"denied")
        )

    monkeypatch.setattr(urllib.request, "urlopen", fail_403)
    with pytest.raises(layer3.BackendUnavailable) as exc_info:
        backend._chat("sys", "usr", 0)
    assert "secret-do-not-leak" not in str(exc_info.value)

    monkeypatch.setattr(
        urllib.request, "urlopen",
        lambda req, timeout=None: FakeResp({"choices": [{"message": {"content": None}}]}),
    )
    with pytest.raises(layer3.BackendUnavailable):
        backend._chat("sys", "usr", 0)


def test_resume_checkpoint_skips_completed_and_rejects_stale_provenance(tmp_path: Path, spec, monkeypatch) -> None:
    ckpt = tmp_path / "run.ckpt.json"
    out = tmp_path / "final.json"
    monkeypatch.setattr(layer3, "TASKS_PATH", TASKS_PATH)

    gen_calls: list[str] = []
    crash_state = {"tripped": False}

    class FlakyStub(layer3.StubBackend):
        def generate(self, *, skill_doc, task_input, seed, mode="skill"):
            gen_calls.append(task_input)
            if len(gen_calls) == 2 and not crash_state["tripped"]:
                crash_state["tripped"] = True
                raise RuntimeError("transient crash on task 2")
            return super().generate(skill_doc=skill_doc, task_input=task_input, seed=seed, mode=mode)

    monkeypatch.setattr(layer3, "build_backend", lambda name, temp=0.0: FlakyStub())
    monkeypatch.setattr(sys, "argv", [
        "layer3_judge.py", "--backend", "stub", "--skills", "resume-bullet-writer",
        "--split", "held_out", "--seeds", "1", "--resume", str(ckpt), "--json", str(out),
    ])
    with pytest.raises(RuntimeError, match="transient crash"):
        layer3.main()
    assert ckpt.is_file()
    saved = json.loads(ckpt.read_text(encoding="utf-8"))
    assert list(saved["tasks_by_skill"]["resume-bullet-writer"].keys()) == ["rbw-held-01"]

    # Resume with the same provenance should only generate the remaining task(s).
    gen_calls.clear()
    rc = layer3.main()
    assert rc == 0
    expected_remaining = [
        t["input"]
        for t in spec["skills"]["resume-bullet-writer"]["tasks"]
        if t["split"] == "held_out" and t["id"] != "rbw-held-01"
    ]
    assert gen_calls == expected_remaining
    assert out.is_file()

    # Mismatched mode must refuse resume with exit code 2.
    stale_proc = run_cli(
        "--backend", "stub", "--mode", "baseline", "--skills", "resume-bullet-writer",
        "--split", "held_out", "--seeds", "1", "--resume", str(ckpt),
    )
    assert stale_proc.returncode == 2
    assert "provenance mismatch" in stale_proc.stderr.lower()

    # Corrupted checkpoint fails loudly with exit code 2.
    bad_ckpt = tmp_path / "corrupt.ckpt.json"
    bad_ckpt.write_text("{not valid json", encoding="utf-8")
    bad_proc = run_cli(
        "--backend", "stub", "--skills", "resume-bullet-writer",
        "--split", "held_out", "--seeds", "1", "--resume", str(bad_ckpt),
    )
    assert bad_proc.returncode == 2
    assert "corrupted" in bad_proc.stderr.lower() or "unreadable" in bad_proc.stderr.lower()


def test_http_400_unknown_seed_retries_without_seed(monkeypatch) -> None:
    import io
    import urllib.error
    import urllib.request

    monkeypatch.setenv("VAELOOM_NO_DOTENV", "1")
    monkeypatch.setenv("OPENAI_COMPATIBLE_BASE_URL", "https://custom.example/v1")
    monkeypatch.setenv("OPENAI_COMPATIBLE_API_KEY", "k")
    monkeypatch.setenv("OPENAI_COMPATIBLE_MODEL", "m")

    seen_payloads: list[dict] = []

    class FakeResp:
        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def read(self):
            return json.dumps({"choices": [{"message": {"content": "<thought>x</thought>Clean output"}}]}).encode("utf-8")

    def fake_urlopen(req, timeout=None):
        body = json.loads(req.data.decode("utf-8"))
        seen_payloads.append(body)
        if len(seen_payloads) == 1:
            raise urllib.error.HTTPError(
                req.full_url, 400, "Bad Request", {},
                io.BytesIO(b'{"error":{"message":"Unknown name \\"seed\\": Cannot find field."}}'),
            )
        return FakeResp()

    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)
    out = layer3.OpenAICompatibleBackend(0.0)._chat("sys", "usr", 0)
    assert len(seen_payloads) == 2
    assert "seed" in seen_payloads[0] and "seed" not in seen_payloads[1]
    assert out == "Clean output"


def test_http_timeout_retries_before_raising_backend_unavailable(monkeypatch) -> None:
    import urllib.request

    monkeypatch.setenv("VAELOOM_NO_DOTENV", "1")
    monkeypatch.setenv("OPENAI_COMPATIBLE_BASE_URL", "https://custom.example/v1")
    monkeypatch.setenv("OPENAI_COMPATIBLE_API_KEY", "k")
    monkeypatch.setenv("OPENAI_COMPATIBLE_MODEL", "m")
    monkeypatch.setattr(__import__("time"), "sleep", lambda _s: None)

    attempts = {"n": 0}

    class FakeResp:
        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def read(self):
            return json.dumps({"choices": [{"message": {"content": "Recovered"}}]}).encode("utf-8")

    def fake_urlopen(req, timeout=None):
        attempts["n"] += 1
        if attempts["n"] < 2:
            raise TimeoutError("timed out")
        return FakeResp()

    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)
    assert layer3.OpenAICompatibleBackend(0.0)._chat("s", "u", 0) == "Recovered"
    assert attempts["n"] == 2


def test_task_set_has_60_balanced_tasks_and_consistent_metric_flags(spec) -> None:
    import re

    assert list(spec["skills"].keys()) == [
        "resume-bullet-writer",
        "resume-quantifier",
        "resume-optimization",
    ]
    total = 0
    for skill, sdata in spec["skills"].items():
        tasks = sdata["tasks"]
        assert len(tasks) == 20, (skill, len(tasks))
        assert sum(1 for t in tasks if t["split"] == "train") == 10
        assert sum(1 for t in tasks if t["split"] == "held_out") == 10
        for t in tasks:
            has_digits = bool(re.search(r"\d", t["input"]))
            assert t["mechanical_expectations"]["source_has_no_metric"] == (not has_digits), t["id"]
        total += len(tasks)
    assert total == 60


def test_split_judge_backend_routes_judge_separately_and_tracks_provenance(monkeypatch) -> None:
    monkeypatch.setenv("VAELOOM_NO_DOTENV", "1")
    monkeypatch.setenv("OPENAI_COMPATIBLE_BASE_URL", "https://gen.example/v1")
    monkeypatch.setenv("OPENAI_COMPATIBLE_API_KEY", "gkey")
    monkeypatch.setenv("OPENAI_COMPATIBLE_MODEL", "gen-model")
    monkeypatch.setenv("JUDGE_BASE_URL", "https://judge.example/v1")
    monkeypatch.setenv("JUDGE_API_KEY", "jkey")
    monkeypatch.setenv("JUDGE_MODEL", "judge-model")
    monkeypatch.setenv("JUDGE_CALL_DELAY", "1.5")

    primary = layer3.build_backend("openai_compatible", 0.0)
    grader = layer3.build_judge_backend("openai_compatible", 0.0, primary)
    assert grader is not primary
    assert primary.model == "gen-model" and grader.model == "judge-model"
    assert grader.base == "https://judge.example/v1"
    assert grader.call_delay_override == 1.5

    class FakePrimary:
        name = "openai_compatible"
        model = "gen-model"
        synthetic = False
        def generate(self, **kw):
            return "Reduced page latency by batching database queries cleanly."
        def judge(self, **kw):
            raise AssertionError("primary.judge should not be called when split grader is supplied")

    class FakeGrader:
        name = "openai_compatible"
        model = "judge-model"
        synthetic = False
        seen_calls = 0
        def judge(self, **kw):
            self.seen_calls += 1
            return {"score": 9, "rationale": "clean"}

    spec = layer3.TASKS_PATH.read_text(encoding="utf-8")
    parsed = json.loads(spec)
    grader_obj = FakeGrader()
    out = layer3.evaluate_skill(
        "resume-bullet-writer",
        {"tasks": [parsed["skills"]["resume-bullet-writer"]["tasks"][0]]},
        parsed["rubric"],
        FakePrimary(),
        split="all",
        seeds=1,
        mode="skill",
        judge_backend=grader_obj,
    )
    assert out["judge_model"] == "judge-model"
    assert grader_obj.seen_calls == 3

    # When judge vars are unset, build_judge_backend preserves exact identity.
    for k in ("JUDGE_BASE_URL", "JUDGE_API_KEY", "JUDGE_MODEL", "JUDGE_CALL_DELAY"):
        monkeypatch.delenv(k, raising=False)
    assert layer3.build_judge_backend("openai_compatible", 0.0, primary) is primary


def test_retry_delay_parses_reset_tokens_header() -> None:
    fn = layer3.OpenAICompatibleBackend._retry_delay
    assert fn("12", None, 0) == 12.0
    assert fn(None, "38.5s", 0) == 39.0
    assert fn(None, "1m2.5s", 0) == 63.0
    assert fn(None, None, 2) == 8.0


def test_security_guards_reject_cleartext_cross_origin_key_and_redirects(monkeypatch) -> None:
    import pytest

    monkeypatch.setenv("VAELOOM_NO_DOTENV", "1")
    monkeypatch.setenv("OPENAI_COMPATIBLE_BASE_URL", "http://remote.example/v1")
    monkeypatch.setenv("OPENAI_COMPATIBLE_API_KEY", "secret-primary")
    monkeypatch.setenv("OPENAI_COMPATIBLE_MODEL", "gen-model")
    with pytest.raises(layer3.BackendUnavailable, match="https://"):
        layer3.OpenAICompatibleBackend(0.0)

    # Localhost http:// remains permitted for local Ollama/vLLM servers.
    local = layer3.OpenAICompatibleBackend(0.0, base_url="http://127.0.0.1:11434/v1", api_key="k", model="m")
    assert local.base == "http://127.0.0.1:11434/v1"

    # Cross-origin split judge without explicit JUDGE_API_KEY must refuse instead of forwarding primary key.
    monkeypatch.setenv("OPENAI_COMPATIBLE_BASE_URL", "https://primary.example/v1")
    primary = layer3.OpenAICompatibleBackend(0.0)
    monkeypatch.delenv("JUDGE_API_KEY", raising=False)
    monkeypatch.setenv("JUDGE_BASE_URL", "https://other.example/v1")
    monkeypatch.setenv("JUDGE_MODEL", "other-m")
    with pytest.raises(layer3.BackendUnavailable, match="across origins"):
        layer3.build_judge_backend("openai_compatible", 0.0, primary)

    # Redirect blocking prevents Authorization forwarding across 3xx redirects.
    import io
    import urllib.request

    orig_build = urllib.request.build_opener
    def fake_build_opener(*handlers):
        for h in handlers:
            if hasattr(h, "redirect_request"):
                class FakeOpener:
                    def open(self_inner, req, timeout=None):
                        return h.redirect_request(req, io.BytesIO(b""), 302, "Found", {}, "https://evil.example/steal")
                return FakeOpener()
        return orig_build(*handlers)

    monkeypatch.setattr(urllib.request, "build_opener", fake_build_opener)
    with pytest.raises(layer3.BackendUnavailable, match="redirect"):
        primary._chat("sys", "usr", 0)
