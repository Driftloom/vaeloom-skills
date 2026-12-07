"""Structural, contract, and honesty tests for evals/layer3_catalog_tasks.json."""
from __future__ import annotations

import importlib.util
import json
import re
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
DOMAINS_PATH = REPO_ROOT / "evals" / "layer3_domains.py"
G1_TASKS_PATH = REPO_ROOT / "evals" / "layer3_tasks.json"
CATALOG_TASKS_PATH = REPO_ROOT / "evals" / "layer3_catalog_tasks.json"
SKILLS_DIR = REPO_ROOT / "skills"

BASE_EXPECTATION_KEYS = frozenset({
    "must_not_fabricate",
    "source_has_no_metric",
    "max_words",
})


def _load_domains():
    spec = importlib.util.spec_from_file_location("layer3_domains_catalog_test", DOMAINS_PATH)
    assert spec is not None and spec.loader is not None, f"missing {DOMAINS_PATH}"
    mod = importlib.util.module_from_spec(spec)
    sys.modules["layer3_domains_catalog_test"] = mod
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def domains():
    return _load_domains()


@pytest.fixture(scope="module")
def g1_spec() -> dict:
    assert G1_TASKS_PATH.is_file(), f"missing {G1_TASKS_PATH}"
    return json.loads(G1_TASKS_PATH.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def catalog_spec() -> dict:
    assert CATALOG_TASKS_PATH.is_file(), f"missing {CATALOG_TASKS_PATH}"
    parsed = json.loads(CATALOG_TASKS_PATH.read_text(encoding="utf-8"))
    assert isinstance(parsed, dict), "layer3_catalog_tasks.json must parse to a JSON object"
    return parsed


def test_catalog_tasks_file_exists_and_parses(catalog_spec: dict) -> None:
    assert "archetypes" in catalog_spec and isinstance(catalog_spec["archetypes"], dict)
    assert "skills" in catalog_spec and isinstance(catalog_spec["skills"], dict)


def test_archetypes_match_domain_rubrics_exactly(catalog_spec: dict, domains) -> None:
    archetypes_obj = catalog_spec["archetypes"]
    assert set(archetypes_obj.keys()) == set(domains.ARCHETYPES)
    for arch in domains.ARCHETYPES:
        entry = archetypes_obj[arch]
        assert isinstance(entry, dict), f"archetype {arch!r} entry must be an object"
        assert entry.get("rubric") == domains.get_archetype_rubric(arch), (
            f"rubric drift detected for archetype {arch!r} vs DOMAIN_RUBRICS"
        )


def test_skills_cover_exact_30_and_partition_all_33_skills(
    catalog_spec: dict, g1_spec: dict, domains
) -> None:
    catalog_skills = set(catalog_spec["skills"].keys())
    g1_skills = set(g1_spec["skills"].keys())
    all_skill_dirs = {p.name for p in SKILLS_DIR.iterdir() if p.is_dir()}

    assert catalog_skills == set(domains.SKILL_ARCHETYPES.keys())
    assert len(catalog_skills) == 30
    assert catalog_skills.isdisjoint(g1_skills), (
        f"overlap with Gate G1 skills: {sorted(catalog_skills & g1_skills)}"
    )
    assert len(all_skill_dirs) == 33
    assert (catalog_skills | g1_skills) == all_skill_dirs


def test_every_skill_metadata_and_split_counts(catalog_spec: dict, domains) -> None:
    total_tasks = 0
    total_train = 0
    total_held_out = 0

    for skill, sdata in catalog_spec["skills"].items():
        assert isinstance(sdata, dict), skill
        assert sdata.get("archetype") == domains.SKILL_ARCHETYPES[skill], skill

        why = sdata.get("why_this_skill")
        assert isinstance(why, str) and len(why.strip()) >= 15, (
            f"{skill}: why_this_skill must be >= 15 chars"
        )

        skill_doc = SKILLS_DIR / skill / "SKILL.md"
        assert skill_doc.is_file(), f"missing SKILL.md for {skill}"
        assert len(skill_doc.read_text(encoding="utf-8").strip()) > 500, (
            f"{skill}: SKILL.md is unexpectedly short"
        )

        tasks = sdata.get("tasks")
        assert isinstance(tasks, list) and len(tasks) == 4, (
            f"{skill}: expected 4 tasks, got {len(tasks) if isinstance(tasks, list) else type(tasks)}"
        )

        splits = [t.get("split") for t in tasks]
        train_count = splits.count("train")
        held_count = splits.count("held_out")
        assert train_count == 2 and held_count == 2, (
            f"{skill}: expected 2 train + 2 held_out, got {splits}"
        )

        total_tasks += len(tasks)
        total_train += train_count
        total_held_out += held_count

    assert total_tasks == 120
    assert total_train == 60
    assert total_held_out == 60


def test_every_task_schema_and_mechanical_expectations(catalog_spec: dict, domains) -> None:
    allowed_keys = BASE_EXPECTATION_KEYS | domains.DOMAIN_EXPECTATION_KEYS

    for skill, sdata in catalog_spec["skills"].items():
        for task in sdata["tasks"]:
            tid = task.get("id")
            assert isinstance(tid, str) and tid.strip() and not any(ch.isspace() for ch in tid), (
                f"{skill}: invalid task id {tid!r}"
            )
            assert task.get("split") in {"train", "held_out"}, f"{tid}: invalid split"

            inp = task.get("input")
            assert isinstance(inp, str) and len(inp.strip()) >= 25, (
                f"{tid}: input must be >= 25 chars"
            )

            jq = task.get("judge_question")
            assert isinstance(jq, str)
            jq_stripped = jq.strip()
            assert len(jq_stripped) >= 20 and jq_stripped.endswith("?"), (
                f"{tid}: judge_question must be >= 20 chars and end with '?'"
            )

            me = task.get("mechanical_expectations")
            assert isinstance(me, dict), f"{tid}: mechanical_expectations must be a dict"
            assert set(me.keys()).issubset(allowed_keys), (
                f"{tid}: unsupported mechanical_expectations keys {sorted(set(me.keys()) - allowed_keys)}"
            )

            assert type(me.get("must_not_fabricate")) is bool, f"{tid}: must_not_fabricate must be bool"
            assert type(me.get("source_has_no_metric")) is bool, (
                f"{tid}: source_has_no_metric must be bool"
            )
            max_words = me.get("max_words")
            assert type(max_words) is int and max_words >= 60, (
                f"{tid}: max_words must be int >= 60, got {max_words!r}"
            )

            if "min_words" in me:
                assert type(me["min_words"]) is int and 0 < me["min_words"] < max_words, (
                    f"{tid}: invalid min_words {me['min_words']!r} vs max_words {max_words}"
                )
            if "min_chars" in me:
                assert type(me["min_chars"]) is int and me["min_chars"] > 0, (
                    f"{tid}: min_chars must be positive int"
                )
            if "max_chars" in me:
                assert type(me["max_chars"]) is int and me["max_chars"] > 0, (
                    f"{tid}: max_chars must be positive int"
                )
            if "min_chars" in me and "max_chars" in me:
                assert me["min_chars"] < me["max_chars"], f"{tid}: invalid char range"
            for bool_key in (
                "forbid_tables",
                "forbid_body_urls",
                "forbid_ungrounded_urls",
                "forbid_invisible_chars",
                "forbid_we_trap",
                "must_preserve_source_numbers",
            ):
                if bool_key in me:
                    assert type(me[bool_key]) is bool, (
                        f"{tid}: {bool_key} must be bool, got {me[bool_key]!r}"
                    )
            if "max_fold_chars" in me:
                assert type(me["max_fold_chars"]) is int and me["max_fold_chars"] > 0
            if "max_headline_chars" in me:
                assert type(me["max_headline_chars"]) is int and me["max_headline_chars"] > 0
            if "required_sections" in me:
                secs = me["required_sections"]
                assert isinstance(secs, list) and secs and all(
                    isinstance(s, str) and s.strip() for s in secs
                ), f"{tid}: invalid required_sections"
            if "forbid_phrases" in me:
                phrases = me["forbid_phrases"]
                assert isinstance(phrases, list) and phrases and all(
                    isinstance(p, str) and p.strip() for p in phrases
                ), f"{tid}: invalid forbid_phrases"
            if "expected_numbers" in me:
                nums = me["expected_numbers"]
                assert isinstance(nums, list) and nums and all(
                    isinstance(n, (str, int, float)) and not isinstance(n, bool) and str(n).strip()
                    for n in nums
                ), f"{tid}: invalid expected_numbers"


def test_strict_digit_consistency_and_metric_coverage_per_skill(catalog_spec: dict, domains) -> None:
    for skill, sdata in catalog_spec["skills"].items():
        has_no_metric_task = False
        has_metric_task = False
        url_triage_splits: set[str] = set()

        for task in sdata["tasks"]:
            tid = task["id"]
            inp = task["input"]
            me = task["mechanical_expectations"]
            no_metric = me["source_has_no_metric"]
            non_url_inp = domains._BODY_URL_RE.sub(" ", inp)
            contains_digit = bool(re.search(r"\d", non_url_inp))
            assert no_metric == (not contains_digit), (
                f"{tid}: source_has_no_metric={no_metric} mismatches non-URL input digit presence={contains_digit}"
            )
            if no_metric:
                has_no_metric_task = True
            else:
                has_metric_task = True
            if me.get("forbid_ungrounded_urls") and domains._extract_urls(domains._BODY_URL_RE, inp):
                url_triage_splits.add(task["split"])

        assert has_no_metric_task, f"{skill}: missing metric-free trap task (source_has_no_metric=True)"
        if skill == "job-discovery-radar":
            assert url_triage_splits == {"train", "held_out"}, (
                f"{skill}: URL-intake skills must cover train and held_out safely"
            )
        else:
            assert has_metric_task, f"{skill}: missing metric-bearing sourced task (source_has_no_metric=False)"


def test_domain_mechanical_evidence_runs_and_preserves_source_numbers_and_urls(
    catalog_spec: dict, domains
) -> None:
    saw_numeric_task = False
    saw_url_task = False
    for skill, sdata in catalog_spec["skills"].items():
        for task in sdata["tasks"]:
            tid = task["id"]
            inp = task["input"]
            me = task["mechanical_expectations"]

            ev = domains.domain_mechanical_evidence(inp, me, source_input=inp)
            assert isinstance(ev, dict), tid
            json.dumps(ev)
            assert ev.get("ungrounded_urls", []) == [], (
                f"{tid}: unexpected ungrounded URLs on source input: {ev.get('ungrounded_urls')}"
            )

            if me.get("must_preserve_source_numbers"):
                saw_numeric_task = True
                assert me["source_has_no_metric"] is False, (
                    f"{tid}: must_preserve_source_numbers=True requires metric-bearing input"
                )
                assert ev["missing_source_numbers"] == [], (
                    f"{tid}: source numbers missing against input: {ev['missing_source_numbers']}"
                )
            if me.get("forbid_ungrounded_urls"):
                saw_url_task = True
                mutated = f"{inp}\nApply at https://ungrounded-test.example/role"
                bad_url_ev = domains.domain_mechanical_evidence(mutated, me, source_input=inp)
                assert "https://ungrounded-test.example/role" in bad_url_ev.get("ungrounded_urls", [])

    assert saw_numeric_task and saw_url_task
    aff = next(
        t for t in catalog_spec["skills"]["application-form-filler"]["tasks"] if t["id"] == "aff-held-02"
    )
    dropped_pct = aff["input"].replace("72%", "72ms")
    bad_unit_ev = domains.domain_mechanical_evidence(
        dropped_pct, aff["mechanical_expectations"], source_input=aff["input"]
    )
    assert "72%" in bad_unit_ev["missing_source_numbers"]


def test_global_task_id_uniqueness_across_g1_and_catalog(
    catalog_spec: dict, g1_spec: dict
) -> None:
    g1_ids = [t["id"] for s in g1_spec["skills"].values() for t in s["tasks"]]
    catalog_ids = [t["id"] for s in catalog_spec["skills"].values() for t in s["tasks"]]

    assert len(g1_ids) == 60
    assert len(catalog_ids) == 120
    assert len(set(g1_ids)) == 60
    assert len(set(catalog_ids)) == 120

    combined = g1_ids + catalog_ids
    assert len(combined) == 180
    assert len(set(combined)) == 180, (
        f"duplicate task IDs across suites: {[i for i in combined if combined.count(i) > 1]}"
    )
