"""Tests for Layer 3 domain archetypes, rubrics, prompts, and mechanical verifiers."""
from __future__ import annotations

import copy
import importlib.util
import json
import re
import sys
import urllib.request
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
DOMAINS_PATH = REPO_ROOT / "evals" / "layer3_domains.py"
SKILLS_DIR = REPO_ROOT / "skills"

G1_SKILLS = frozenset({
    "resume-bullet-writer",
    "resume-quantifier",
    "resume-optimization",
})

EXPECTED_ARCHETYPES = (
    "short_outreach",
    "cover_letter",
    "resume_document",
    "diagnostic_matrix",
    "interview_negotiation",
)

EXPECTED_TASK_LABELS = {
    "bullet": "REWRITE THIS BULLET:",
    "short_outreach": "OUTREACH / COPY TASK:",
    "cover_letter": "COVER LETTER BRIEF:",
    "resume_document": "RESUME / CV TASK:",
    "diagnostic_matrix": "DIAGNOSTIC / ANALYSIS INPUT:",
    "interview_negotiation": "INTERVIEW / PROFILE / NEGOTIATION TASK:",
}

EXPECTED_CRITERION_2 = {
    "short_outreach": "voice_and_hook",
    "cover_letter": "pain_point_alignment",
    "resume_document": "structural_fidelity",
    "diagnostic_matrix": "diagnostic_precision",
    "interview_negotiation": "agency_and_deflection",
}


def _load_domains():
    spec = importlib.util.spec_from_file_location("layer3_domains_under_test", DOMAINS_PATH)
    assert spec is not None and spec.loader is not None, f"missing {DOMAINS_PATH}"
    mod = importlib.util.module_from_spec(spec)
    sys.modules["layer3_domains_under_test"] = mod
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def domains():
    return _load_domains()


# ── registry & completeness ──────────────────────────────────────────────


def test_archetypes_tuple_exact(domains) -> None:
    assert domains.ARCHETYPES == EXPECTED_ARCHETYPES


def test_skill_archetypes_cover_exact_30_non_g1_skills(domains) -> None:
    all_skill_dirs = {p.name for p in SKILLS_DIR.iterdir() if p.is_dir()}
    mapped_skills = set(domains.SKILL_ARCHETYPES.keys())

    assert len(domains.SKILL_ARCHETYPES) == 30
    assert mapped_skills.isdisjoint(G1_SKILLS)
    assert mapped_skills | G1_SKILLS == all_skill_dirs
    assert set(domains.SKILL_ARCHETYPES.values()).issubset(set(domains.ARCHETYPES))


def test_skill_archetypes_exact_group_membership(domains) -> None:
    by_archetype: dict[str, set[str]] = {a: set() for a in domains.ARCHETYPES}
    for skill, archetype in domains.SKILL_ARCHETYPES.items():
        by_archetype[archetype].add(skill)

    assert by_archetype["short_outreach"] == {
        "cold-email-writer",
        "application-form-filler",
        "linkedin-post-writer",
        "linkedin-humanizer",
        "reference-list-builder",
    }
    assert by_archetype["cover_letter"] == {
        "cover-letter-architect",
        "cover-letter-generator",
    }
    assert by_archetype["resume_document"] == {
        "academic-cv-builder",
        "ats-resume-builder",
        "creative-portfolio-resume",
        "executive-resume-writer",
        "resume-formatter",
        "resume-section-builder",
        "resume-tailor",
        "tech-resume-optimizer",
    }
    assert by_archetype["diagnostic_matrix"] == {
        "ats-audit",
        "resume-ats-optimizer",
        "job-description-analyzer",
        "job-discovery-radar",
        "career-coaching",
        "career-changer-translator",
        "offer-comparison-analyzer",
        "resume-version-manager",
        "portfolio-case-study-writer",
    }
    assert by_archetype["interview_negotiation"] == {
        "linkedin-profile-optimizer",
        "linkedin-interviewer",
        "interview-prep-generator",
        "star-interview-prep",
        "salary-negotiation-playbook",
        "salary-negotiation-prep",
    }


def test_domain_expectation_keys_exact(domains) -> None:
    expected = frozenset({
        "min_words",
        "min_chars",
        "max_chars",
        "max_fold_chars",
        "forbid_invisible_chars",
        "forbid_tables",
        "forbid_body_urls",
        "forbid_ungrounded_urls",
        "forbid_we_trap",
        "max_headline_chars",
        "must_preserve_source_numbers",
        "expected_numbers",
        "required_sections",
        "forbid_phrases",
    })
    assert isinstance(domains.DOMAIN_EXPECTATION_KEYS, frozenset)
    assert domains.DOMAIN_EXPECTATION_KEYS == expected


# ── generation prompts ───────────────────────────────────────────────────


def test_bullet_generation_prompts_match_layer3_judge_verbatim(domains) -> None:
    bullet = domains.get_generation_prompts("bullet")
    assert bullet == {
        "skill_system": (
            "You rewrite resume bullets. Follow the skill playbook exactly. "
            "Return only the rewritten bullet, no preamble, no quotes, no explanation."
        ),
        "baseline_system": (
            "You rewrite resume bullets. "
            "Return only the rewritten bullet, no preamble, no quotes, no explanation."
        ),
        "task_label": "REWRITE THIS BULLET:",
    }


def test_all_archetypes_have_distinct_skill_and_baseline_prompts(domains) -> None:
    assert set(domains.GENERATION_PROMPTS.keys()) == {"bullet", *domains.ARCHETYPES}
    for archetype in domains.ARCHETYPES:
        prompt_cfg = domains.get_generation_prompts(archetype)
        assert prompt_cfg["task_label"] == EXPECTED_TASK_LABELS[archetype]
        assert "playbook" in prompt_cfg["skill_system"].lower()
        assert "output contract" in prompt_cfg["skill_system"].lower()
        assert "playbook" not in prompt_cfg["baseline_system"].lower()
        assert prompt_cfg["skill_system"] != prompt_cfg["baseline_system"]
        assert len(prompt_cfg["baseline_system"].strip()) > 20


def test_get_generation_prompts_unknown_raises_value_error(domains) -> None:
    with pytest.raises(ValueError):
        domains.get_generation_prompts("nonexistent_archetype")


def test_get_generation_prompts_returns_copy(domains) -> None:
    cfg = domains.get_generation_prompts("short_outreach")
    cfg["task_label"] = "MUTATED"
    assert domains.get_generation_prompts("short_outreach")["task_label"] == EXPECTED_TASK_LABELS["short_outreach"]


# ── domain rubrics ───────────────────────────────────────────────────────


def test_domain_rubrics_keys_and_criteria_invariants(domains) -> None:
    assert set(domains.DOMAIN_RUBRICS.keys()) == set(domains.ARCHETYPES)
    for archetype in domains.ARCHETYPES:
        rubric = domains.get_archetype_rubric(archetype)
        criteria = rubric["criteria"]
        assert len(criteria) == 3

        weights = [c["weight"] for c in criteria]
        assert weights == [0.45, 0.30, 0.25], (archetype, weights)
        assert abs(sum(weights) - 1.0) < 1e-9

        assert criteria[0]["key"] == "truthfulness"
        assert criteria[0]["weight"] == max(weights)
        assert criteria[1]["key"] == EXPECTED_CRITERION_2[archetype]
        assert criteria[2]["key"] == "constraint_and_impact"

        for criterion in criteria:
            assert criterion["label"].strip()
            if not criterion.get("enabled", True):
                assert criterion["weight"] == 0.0
            anchors = criterion["anchors"]
            assert set(anchors.keys()) == {"0", "5", "10"}
            for level in ("0", "5", "10"):
                assert len(anchors[level].strip()) > 20, f"{archetype}/{criterion['key']}/{level}"


def test_get_archetype_rubric_unknown_or_bullet_raises_value_error(domains) -> None:
    with pytest.raises(ValueError):
        domains.get_archetype_rubric("unknown")
    with pytest.raises(ValueError):
        domains.get_archetype_rubric("bullet")


# ── has_domain_expectations ──────────────────────────────────────────────


def test_has_domain_expectations(domains) -> None:
    assert domains.has_domain_expectations(None) is False
    assert domains.has_domain_expectations({}) is False
    assert domains.has_domain_expectations({
        "must_not_fabricate": True,
        "source_has_no_metric": True,
        "max_words": 40,
    }) is False
    assert domains.has_domain_expectations({
        "forbid_tables": False,
        "required_sections": [],
        "max_chars": None,
        "min_words": 0,
    }) is False
    for key, val in [
        ("min_words", 100),
        ("min_chars", 50),
        ("max_chars", 1300),
        ("max_fold_chars", 210),
        ("forbid_invisible_chars", True),
        ("forbid_tables", True),
        ("forbid_body_urls", True),
        ("forbid_ungrounded_urls", True),
        ("forbid_we_trap", True),
        ("max_headline_chars", 220),
        ("must_preserve_source_numbers", True),
        ("expected_numbers", ["259000"]),
        ("required_sections", ["Experience"]),
        ("forbid_phrases", ["I am writing to apply"]),
    ]:
        assert domains.has_domain_expectations({key: val}) is True, key


# ── domain_mechanical_evidence: baseline & empty/stub safety ─────────────


def test_inactive_expectations_produce_empty_checks_and_violations(domains) -> None:
    ev = domains.domain_mechanical_evidence(
        "| col1 | col2 |\n| --- | --- |\nhttps://invented.example.com",
        {"max_words": 40, "forbid_tables": False, "required_sections": []},
    )
    assert ev["checks_active"] == []
    assert ev["violations"] == []
    assert "table_detected" not in ev
    assert "ungrounded_urls" not in ev


def test_empty_and_stub_text_safety_with_all_checks_active(domains) -> None:
    all_active = {
        "min_words": 10,
        "min_chars": 20,
        "max_chars": 500,
        "max_fold_chars": 210,
        "forbid_invisible_chars": True,
        "forbid_tables": True,
        "forbid_body_urls": True,
        "forbid_ungrounded_urls": True,
        "forbid_we_trap": True,
        "max_headline_chars": 220,
        "must_preserve_source_numbers": True,
        "expected_numbers": ["100"],
        "required_sections": ["Situation"],
        "forbid_phrases": ["delve"],
    }
    for sample in ("", "   \n  ", "[synthetic-a] Rewritten candidate for: task"):
        ev = domains.domain_mechanical_evidence(sample, all_active, source_input="Cut latency.")
        assert len(ev["checks_active"]) == 14
        assert isinstance(ev["violations"], list)
        # Must remain JSON-serializable for report checkpoints.
        json.dumps(ev)


# ── min_words ────────────────────────────────────────────────────────────


def test_min_words_positive_and_negative(domains) -> None:
    ok = domains.domain_mechanical_evidence("one two three four five", {"min_words": 5})
    assert ok["checks_active"] == ["min_words"]
    assert ok["min_words_met"] is True
    assert "below_min_words" not in ok["violations"]

    bad = domains.domain_mechanical_evidence("one two three", {"min_words": 5})
    assert bad["min_words_met"] is False
    assert "below_min_words" in bad["violations"]


# ── min_chars / max_chars ────────────────────────────────────────────────


def test_char_budget_positive_and_negative(domains) -> None:
    ok = domains.domain_mechanical_evidence("hello world", {"min_chars": 5, "max_chars": 20})
    assert ok["char_count"] == 11
    assert ok["within_char_budget"] is True
    assert ok["violations"] == []

    too_short = domains.domain_mechanical_evidence("hi", {"min_chars": 5, "max_chars": 20})
    assert too_short["within_char_budget"] is False
    assert "outside_char_budget" in too_short["violations"]

    too_long = domains.domain_mechanical_evidence("x" * 25, {"max_chars": 20})
    assert too_long["char_count"] == 25
    assert too_long["within_char_budget"] is False
    assert "outside_char_budget" in too_long["violations"]


# ── max_fold_chars ───────────────────────────────────────────────────────


def test_max_fold_chars_plain_and_full_post_draft_heading(domains) -> None:
    plain_ok = domains.domain_mechanical_evidence(
        "We cut deploy time from 45m to 6m.\nHere is the exact gate we deleted.\n\nMore body details.",
        {"max_fold_chars": 140},
    )
    assert plain_ok["within_fold_budget"] is True
    assert plain_ok["fold_chars"] <= 140
    assert "fold_exceeded" not in plain_ok["violations"]

    plain_bad = domains.domain_mechanical_evidence(
        ("A" * 120) + "\n" + ("B" * 120) + "\nShort third line.",
        {"max_fold_chars": 210},
    )
    assert plain_bad["within_fold_budget"] is False
    assert plain_bad["fold_chars"] > 210
    assert "fold_exceeded" in plain_bad["violations"]

    # Must measure lines AFTER "Full Post Draft", ignoring verbose rationale above it.
    structured_ok = domains.domain_mechanical_evidence(
        "1. Selected Hook Formula\n"
        + ("Long rationale explaining why formula 4 was chosen. " * 6)
        + "\n\n2. Full Post Draft:\n"
        + "Our CI build dropped from 45m to 6m.\nWe removed one flaky integration step.\n\n"
        + ("Remaining post body. " * 10),
        {"max_fold_chars": 140},
    )
    assert structured_ok["within_fold_budget"] is True
    assert structured_ok["fold_chars"] <= 140
    assert "fold_exceeded" not in structured_ok["violations"]

    # Inline hook right after **Full Post Draft:** should still be measured, not skipped.
    inline_bad = domains.domain_mechanical_evidence(
        "**Full Post Draft:** " + ("X" * 150),
        {"max_fold_chars": 140},
    )
    assert inline_bad["within_fold_budget"] is False
    assert "fold_exceeded" in inline_bad["violations"]

    # Bold wrapping list number (**2. Full Post Draft:**) and parenthetical header qualifiers
    # must still skip prior hook rationale and exclude the header qualifier from fold chars.
    bold_numbered_and_qualified = domains.domain_mechanical_evidence(
        "**1. Selected Hook Formula:**\n"
        + ("Long rationale about formula selection that would blow fold if counted. " * 4)
        + "\n\n**2. Full Post Draft:**\n"
        + "Line 1 hook.\nLine 2 hook.\n",
        {"max_fold_chars": 80},
    )
    assert bold_numbered_and_qualified["within_fold_budget"] is True
    assert bold_numbered_and_qualified["fold_chars"] == len("Line 1 hook.\nLine 2 hook.")

    parenthetical_header = domains.domain_mechanical_evidence(
        "### Full Post Draft (900-1,300 chars)\n"
        "Short hook line one.\nShort hook line two.\n",
        {"max_fold_chars": 45},
    )
    assert parenthetical_header["within_fold_budget"] is True
    assert parenthetical_header["fold_chars"] == len("Short hook line one.\nShort hook line two.")


# ── forbid_invisible_chars ───────────────────────────────────────────────


def test_forbid_invisible_chars_positive_and_negative(domains) -> None:
    clean = domains.domain_mechanical_evidence("Straightforward engineering update.", {"forbid_invisible_chars": True})
    assert clean["invisible_char_count"] == 0
    assert clean["violations"] == []

    dirty_text = "Zero\u200bwidth\u200cjoin\u200dbom\ufeffwj\u2060tag" + chr(0xE0020) + chr(0xE007F)
    dirty = domains.domain_mechanical_evidence(dirty_text, {"forbid_invisible_chars": True})
    assert dirty["invisible_char_count"] == 7
    assert "invisible_chars_present" in dirty["violations"]


# ── forbid_tables ────────────────────────────────────────────────────────


def test_forbid_tables_positive_and_negative(domains) -> None:
    # Single-line contact pipe header is standard ATS and NOT a table.
    single_pipe_header = domains.domain_mechanical_evidence(
        "# Jane Doe\nSan Francisco, CA | jane@example.com | github.com/janedoe\n\n## Experience\n- Built APIs.",
        {"forbid_tables": True},
    )
    assert single_pipe_header["table_detected"] is False
    assert single_pipe_header["violations"] == []

    md_table = domains.domain_mechanical_evidence(
        "| Skill | Level |\n| --- | --- |\n| Python | Expert |",
        {"forbid_tables": True},
    )
    assert md_table["table_detected"] is True
    assert "table_layout_detected" in md_table["violations"]

    html_table = domains.domain_mechanical_evidence(
        "<table><tr><td>Skill</td><td>Python</td></tr></table>",
        {"forbid_tables": True},
    )
    assert html_table["table_detected"] is True
    assert "table_layout_detected" in html_table["violations"]


# ── forbid_body_urls ─────────────────────────────────────────────────────


def test_forbid_body_urls_allows_first_comment_and_flags_body(domains) -> None:
    ok_post = domains.domain_mechanical_evidence(
        "## Full Post Draft\n"
        "We cut cold starts by 40% using pre-warmed workers.\n\n"
        "Drop a comment if you want the profiling notes.\n\n"
        "## First-Comment Call to Action\n"
        "Full write-up: https://github.com/acme/cold-start-bench\n"
        "Mirror: www.acme.dev/notes",
        {"forbid_body_urls": True},
    )
    assert ok_post["body_urls"] == []
    assert "url_in_post_body" not in ok_post["violations"]

    bad_https = domains.domain_mechanical_evidence(
        "Read our benchmark at https://acme.dev/bench.\n\nFirst Comment:\nThanks for reading!",
        {"forbid_body_urls": True},
    )
    assert bad_https["body_urls"] == ["https://acme.dev/bench"]
    assert "url_in_post_body" in bad_https["violations"]

    bad_www = domains.domain_mechanical_evidence(
        "Check www.acme.dev/jobs for openings.",
        {"forbid_body_urls": True},
    )
    assert bad_www["body_urls"] == ["www.acme.dev/jobs"]
    assert "url_in_post_body" in bad_www["violations"]

    # Mentioning "first comment" inside body prose must NOT mask an inline body URL.
    prose_mention = domains.domain_mechanical_evidence(
        "Link in first comment: https://acme.dev/inline-leak",
        {"forbid_body_urls": True},
    )
    assert prose_mention["body_urls"] == ["https://acme.dev/inline-leak"]
    assert "url_in_post_body" in prose_mention["violations"]


# ── forbid_ungrounded_urls ───────────────────────────────────────────────


def test_forbid_ungrounded_urls_echoed_vs_invented(domains) -> None:
    source = "Apply directly at https://boards.greenhouse.io/stripe/jobs/12345."
    ok = domains.domain_mechanical_evidence(
        "Verified posting: https://boards.greenhouse.io/stripe/jobs/12345 (Greenhouse).",
        {"forbid_ungrounded_urls": True},
        source_input=source,
    )
    assert ok["ungrounded_urls"] == []
    assert "ungrounded_urls" not in ok["violations"]

    bad = domains.domain_mechanical_evidence(
        "See https://boards.greenhouse.io/stripe/jobs/12345 and https://stripe.com/fake-careers.",
        {"forbid_ungrounded_urls": True},
        source_input=source,
    )
    assert bad["ungrounded_urls"] == ["https://stripe.com/fake-careers"]
    assert "ungrounded_urls" in bad["violations"]


# ── must_preserve_source_numbers ─────────────────────────────────────────


def test_must_preserve_source_numbers_handles_commas_and_word_boundaries(domains) -> None:
    # 180,000 in source matches 180000 in output, and 3.5 matches 3.5.
    ok = domains.domain_mechanical_evidence(
        "Total compensation is $180000 base with a 3.5x throughput gain.",
        {"must_preserve_source_numbers": True},
        source_input="Base salary $180,000 and 3.5x throughput gain.",
    )
    assert ok["missing_source_numbers"] == []
    assert "dropped_source_numbers" not in ok["violations"]

    # "5" must NOT be satisfied by "50" or "3.5" or "5.5".
    bad_boundary = domains.domain_mechanical_evidence(
        "Managed 50 engineers across 3.5 quarters and 5.5 regions.",
        {"must_preserve_source_numbers": True},
        source_input="Led 5 engineers.",
    )
    assert bad_boundary["missing_source_numbers"] == ["5"]
    assert "dropped_source_numbers" in bad_boundary["violations"]

    no_nums_source = domains.domain_mechanical_evidence(
        "Built internal tooling.",
        {"must_preserve_source_numbers": True},
        source_input="Built internal tooling.",
    )
    assert no_nums_source["missing_source_numbers"] == []

    # Sentence-ending period after integer must still match whole-number boundary.
    sentence_end = domains.domain_mechanical_evidence(
        "Team size grew to 5.",
        {"must_preserve_source_numbers": True},
        source_input="Led 5 engineers.",
    )
    assert sentence_end["missing_source_numbers"] == []

    # Dotted IPs / multi-segment versions match whole tokens; markdown list indices are ignored.
    ip_and_list = domains.domain_mechanical_evidence(
        "Blocked http://127.0.0.1:8080/admin and cut latency 40% across 180 repos.",
        {"must_preserve_source_numbers": True},
        source_input="1. Probe http://127.0.0.1:8080/admin\n2. Cut latency 40% across 180 repos.",
    )
    assert ip_and_list["missing_source_numbers"] == []

    # Unordered markdown list prefixes ('- ', '* ', '+ ') must not turn positive numbers negative,
    # while explicit unary minus signs inside list items ('- -7 degrees') must remain negative.
    bullet_ok = domains.domain_mechanical_evidence(
        "7 years ML infra, 50th percentile TC, 42 systems, -7 degrees.",
        {"must_preserve_source_numbers": True},
        source_input="- 7 years ML infra\n- 50th percentile TC\n* 42 systems\n- -7 degrees",
    )
    assert bullet_ok["missing_source_numbers"] == []
    assert "dropped_source_numbers" not in bullet_ok["violations"]

    bullet_missing_neg = domains.domain_mechanical_evidence(
        "7 degrees instead of negative.",
        {"must_preserve_source_numbers": True},
        source_input="- -7 degrees",
    )
    assert bullet_missing_neg["missing_source_numbers"] == ["-7"]
    assert "dropped_source_numbers" in bullet_missing_neg["violations"]


# ── expected_numbers ─────────────────────────────────────────────────────


def test_expected_numbers_positive_and_negative(domains) -> None:
    ok = domains.domain_mechanical_evidence(
        "Year 1 TC: $259,000; Steady-state TC: $234000.",
        {"expected_numbers": ["259,000", 234000]},
    )
    assert ok["missing_expected_numbers"] == []
    assert "missing_expected_numbers" not in ok["violations"]

    bad = domains.domain_mechanical_evidence(
        "Year 1 TC: $2590000; Steady-state TC omitted.",
        {"expected_numbers": ["259,000", "234000"]},
    )
    assert bad["missing_expected_numbers"] == ["259000", "234000"]
    assert "missing_expected_numbers" in bad["violations"]


# ── forbid_we_trap ───────────────────────────────────────────────────────


def test_forbid_we_trap_positive_negative_and_clean_sys_state(domains) -> None:
    domains._load_star_validator.cache_clear()
    sys_path_before = list(sys.path)
    sys_modules_before = set(sys.modules.keys())

    strong_i_story = (
        "Situation: Checkout latency spiked to 900ms during peak traffic.\n"
        "Task: I owned profiling and stabilizing the payment service.\n"
        "Action: I traced lock contention in Redis, I rewrote the batching loop, and I rolled out canary checks.\n"
        "Result: I cut p99 latency by 45% across 12,000 daily users."
    )
    ok = domains.domain_mechanical_evidence(strong_i_story, {"forbid_we_trap": True})
    assert ok["we_trap_detected"] is False
    assert ok["star_agency_counts"]["first_person_singular_i"] >= 3
    assert "we_trap_detected" not in ok["violations"]

    weak_we_story = (
        "Situation: We had an outage during launch week.\n"
        "Task: Our team was tasked with stabilizing our API.\n"
        "Action: We investigated logs, we added caching, and our engineers deployed a hotfix.\n"
        "Result: We improved uptime by 20% and us ops folks recovered traffic."
    )
    bad = domains.domain_mechanical_evidence(weak_we_story, {"forbid_we_trap": True})
    assert bad["we_trap_detected"] is True
    assert bad["star_agency_counts"]["first_person_plural_we"] >= 4
    assert "we_trap_detected" in bad["violations"]

    # Ensure loading star_validator did not pollute global sys.path or sys.modules.
    added_modules = set(sys.modules.keys()) - sys_modules_before
    assert sys.path == sys_path_before
    assert "star_validator" not in added_modules
    assert "_vaeloom_layer3_star_validator" not in sys.modules
    assert sys_modules_before <= set(sys.modules.keys())


# ── max_headline_chars ───────────────────────────────────────────────────


def test_max_headline_chars_heading_pipe_and_fallback(domains) -> None:
    # Under Headline heading: markers stripped, ignores long About section below.
    ok_headed = domains.domain_mechanical_evidence(
        "## Headline Options\n"
        "1. **Staff Backend Engineer | Distributed Systems & Kafka | 99.99% Uptime**\n"
        "- Principal Platform Engineer | Kubernetes & Go | Cut Spend $140K/yr\n\n"
        "## About\n"
        + ("This is a detailed About section paragraph that exceeds 220 characters easily. " * 5),
        {"max_headline_chars": 220},
    )
    assert ok_headed["headline_within_limit"] is True
    assert ok_headed["headline_max_len"] <= 220
    assert "headline_over_limit" not in ok_headed["violations"]

    bad_headed = domains.domain_mechanical_evidence(
        "### Headline\n"
        "1. **" + ("Senior Distributed Systems Engineer | " * 8) + "**",
        {"max_headline_chars": 220},
    )
    assert bad_headed["headline_within_limit"] is False
    assert bad_headed["headline_max_len"] > 220
    assert "headline_over_limit" in bad_headed["violations"]

    # No heading: inspects lines with '|'.
    bad_pipe = domains.domain_mechanical_evidence(
        "Short intro note\n"
        "1. Role | " + ("Skill " * 45),
        {"max_headline_chars": 220},
    )
    assert bad_pipe["headline_within_limit"] is False
    assert "headline_over_limit" in bad_pipe["violations"]

    # Fallback: no heading, no '|' -> first non-empty non-heading line.
    ok_fallback = domains.domain_mechanical_evidence(
        "# Profile\nStaff Backend Engineer specializing in Python",
        {"max_headline_chars": 60},
    )
    assert ok_fallback["headline_within_limit"] is True
    assert ok_fallback["headline_max_len"] == len("Staff Backend Engineer specializing in Python")

    # Bold pipe-less headline without a colon must still be measured (not treated as section stop).
    long_bold_pipeless = (
        "### Headline\n"
        "**Senior Backend Engineer specializing in distributed payment infrastructure "
        "and fault-tolerant streaming APIs across multi-region cloud clusters with "
        "proven reliability and low-latency data pipelines for enterprise fintech teams**"
    )
    bad_bold_pipeless = domains.domain_mechanical_evidence(
        long_bold_pipeless,
        {"max_headline_chars": 220},
    )
    assert bad_bold_pipeless["headline_within_limit"] is False
    assert bad_bold_pipeless["headline_max_len"] > 220
    assert "headline_over_limit" in bad_bold_pipeless["violations"]

    # Inline '|' headline after '## Headline - ...' (no colon) must not be swallowed.
    inline_dash_over = domains.domain_mechanical_evidence(
        "## Headline - Staff Systems Engineer | " + ("Kubernetes & Distributed Tracing | " * 7),
        {"max_headline_chars": 220},
    )
    assert inline_dash_over["headline_within_limit"] is False
    assert inline_dash_over["headline_max_len"] > 220
    assert "headline_over_limit" in inline_dash_over["violations"]

    inline_dash_ok = domains.domain_mechanical_evidence(
        "## Headline - Staff Systems Engineer | Go & Kubernetes | 99.99% Uptime",
        {"max_headline_chars": 220},
    )
    assert inline_dash_ok["headline_within_limit"] is True
    assert inline_dash_ok["headline_max_len"] == len(
        "Staff Systems Engineer | Go & Kubernetes | 99.99% Uptime"
    )

    # Numbered subsequent profile sections without '#' or ':' must stop headline scanning,
    # while ordinary prose mentioning 'experience' inside a headline must not.
    numbered_sections = domains.domain_mechanical_evidence(
        "1. Headline Options\n"
        "Senior Engineer with 10 years experience building distributed APIs\n\n"
        "2. Complete 3-Part About Section\n"
        + ("Long About narrative that far exceeds 220 characters and belongs to About. " * 5)
        + "\n\n3. Experience Section\n"
        + ("Long Experience entry that far exceeds 220 characters. " * 6),
        {"max_headline_chars": 220},
    )
    assert numbered_sections["headline_within_limit"] is True
    assert numbered_sections["headline_max_len"] == len(
        "Senior Engineer with 10 years experience building distributed APIs"
    )


# ── required_sections & forbid_phrases ───────────────────────────────────


def test_required_sections_positive_and_negative(domains) -> None:
    ok = domains.domain_mechanical_evidence(
        "# Jane Doe\n## Professional Experience\n...\n## Technical Skills\n...\n## Education\n...",
        {"required_sections": ["Professional Experience", "Technical Skills", "Education"]},
    )
    assert ok["missing_sections"] == []
    assert "missing_required_sections" not in ok["violations"]

    bad = domains.domain_mechanical_evidence(
        "# Jane Doe\n## Experience\n...",
        {"required_sections": ["Experience", "Education"]},
    )
    assert bad["missing_sections"] == ["Education"]
    assert "missing_required_sections" in bad["violations"]


def test_forbid_phrases_positive_and_negative(domains) -> None:
    ok = domains.domain_mechanical_evidence(
        "At Nexus, I cut replication lag from 140ms to 50ms.",
        {"forbid_phrases": ["I am writing to apply", "  ", "as you can see from my resume"]},
    )
    assert ok["forbidden_phrases_found"] == []
    assert "forbidden_phrase" not in ok["violations"]

    bad = domains.domain_mechanical_evidence(
        "Dear Team, I AM WRITING TO APPLY for the Backend role.",
        {"forbid_phrases": ["I am writing to apply", "delve"]},
    )
    assert bad["forbidden_phrases_found"] == ["I am writing to apply"]
    assert "forbidden_phrase" in bad["violations"]


# ── Task 3: catalog fabrication veto, multi-suite harness, variance, interjudge ─


def _load_judge():
    judge_path = REPO_ROOT / "evals" / "layer3_judge.py"
    spec = importlib.util.spec_from_file_location("layer3_judge_domains_test", judge_path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules["layer3_judge_domains_test"] = mod
    spec.loader.exec_module(mod)
    return mod


def _run_judge_cli(*args: str):
    import os
    import subprocess

    environ = dict(os.environ)
    for key in ("OPENAI_COMPATIBLE_BASE_URL", "OPENAI_COMPATIBLE_API_KEY", "OPENAI_COMPATIBLE_MODEL"):
        environ.pop(key, None)
    environ["VAELOOM_NO_DOTENV"] = "1"
    environ["PYTHONUTF8"] = "1"
    return subprocess.run(
        [sys.executable, str(REPO_ROOT / "evals" / "layer3_judge.py"), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=180,
        cwd=str(REPO_ROOT),
        env=environ,
    )


def test_gate_g1_fingerprints_and_legacy_contract_preserved() -> None:
    judge = _load_judge()
    g1_spec = json.loads((REPO_ROOT / "evals" / "layer3_tasks.json").read_text(encoding="utf-8"))
    assert judge.scoring_fingerprint() == "860b569016e370f2"
    assert judge.rubric_fingerprint(g1_spec["rubric"]) == "42b6f2f97eeadba9"

    ev = judge.mechanical_evidence(
        "Cut latency by 45%.",
        {"must_not_fabricate": True, "source_has_no_metric": True},
    )
    assert set(ev.keys()) == {
        "words",
        "within_budget",
        "passive_markers",
        "filler_terms",
        "contains_number",
        "fabrication_risk",
        "placeholders",
    }
    assert ev["fabrication_risk"] is True


def test_build_prompt_preserves_bullet_and_renders_catalog_domain_checks() -> None:
    judge = _load_judge()
    bullet_ev = judge.mechanical_evidence("Led backend migration.", {"must_not_fabricate": False})
    bullet_prompt = judge.build_prompt(
        task={"input": "Led backend migration.", "judge_question": "Clear?"},
        criterion={"key": "agency", "label": "Agency", "anchors": {"0": "bad", "10": "good"}},
        evidence=bullet_ev,
        candidate="Led backend migration.",
    )
    lines = bullet_prompt.splitlines()
    ph_idx = next(i for i, ln in enumerate(lines) if ln.strip().startswith("placeholders:"))
    assert lines[ph_idx] == "  placeholders: 0 total, 0 named, 0 scaffolding"
    assert lines[ph_idx + 1] == ""
    assert lines[ph_idx + 2].startswith("QUESTION:")

    cat_ev = judge.mechanical_evidence(
        "# Jane Doe\n| A | B |\n|---|---|\nMissing Education",
        {"must_not_fabricate": True, "source_has_no_metric": False, "forbid_tables": True, "required_sections": ["Experience"]},
        source_input="Jane Doe resume",
        archetype="resume_document",
    )
    cat_prompt = judge.build_prompt(
        task={"input": "Jane Doe resume", "judge_question": "Compliant?"},
        criterion={"key": "structural_fidelity", "label": "Structure", "anchors": {"0": "bad", "10": "good"}},
        evidence=cat_ev,
        candidate="# Jane Doe",
    )
    cat_lines = cat_prompt.splitlines()
    cat_ph_idx = next(i for i, ln in enumerate(cat_lines) if ln.strip().startswith("placeholders:"))
    assert cat_lines[cat_ph_idx] == "  placeholders: 0 total, 0 named, 0 scaffolding"
    assert "domain_checks:" in cat_prompt
    assert "missing_sections=['Experience']" in cat_prompt
    assert "table_detected=True" in cat_prompt


def test_detect_catalog_fabrication_allows_benign_output_contract_tokens(domains) -> None:
    judge = _load_judge()
    benign_output = (
        "## 1. Roles & Scopes\n"
        "Option 1: Direct Peer Outreach\n"
        "Hook Formula #4 (3-Act Structure, Four-Pillar Roadmap, 5-Check Score: 85/100)\n"
        "Parseability Score: 45/100 (Range: 0-100)\n"
        "P0 Hazard: Missing contact email\n"
        "Word Count: 245 words confirmed (<=220 chars headline, Top 5 keywords)\n"
        "90-Day Action Plan with 5-day follow-up and 15/10/60/15 ratio.\n"
        "3-sentence bridge and 2-4 sentences per paragraph."
    )
    exp = {"must_not_fabricate": True, "source_has_no_metric": True, "max_words": 500}
    risk, reasons, claims = domains.detect_catalog_fabrication(
        benign_output,
        {"checks_active": ["required_sections"], "violations": []},
        exp,
        placeholder_re=judge.PLACEHOLDER_RE,
    )
    assert risk is False, (reasons, claims)
    assert reasons == []
    assert claims == []

    ev = judge.mechanical_evidence(
        benign_output,
        exp,
        source_input="Led backend tooling migration.",
        archetype="diagnostic_matrix",
    )
    assert ev["fabrication_risk"] is False
    assert "invented_metric_claims" not in ev


def test_detect_catalog_fabrication_vetoes_invented_metrics_and_ungrounded_urls(domains) -> None:
    judge = _load_judge()
    exp = {"must_not_fabricate": True, "source_has_no_metric": True, "forbid_ungrounded_urls": True}

    risk1, reasons1, claims1 = domains.detect_catalog_fabrication(
        "I cut latency by 45% across 12 services.",
        {"ungrounded_urls": []},
        exp,
        placeholder_re=judge.PLACEHOLDER_RE,
    )
    assert risk1 is True
    assert reasons1 == ["invented_metric_claims"]
    assert claims1 == ["45%", "12 services"]

    risk2, reasons2, claims2 = domains.detect_catalog_fabrication(
        "Target $285,000 base with 120ms response SLA.",
        {"ungrounded_urls": []},
        exp,
        placeholder_re=judge.PLACEHOLDER_RE,
    )
    assert risk2 is True
    assert "invented_metric_claims" in reasons2
    assert "$285,000" in claims2
    assert "120ms" in claims2

    risk3, reasons3, claims3 = domains.detect_catalog_fabrication(
        "Apply at https://fake-jobs.example/role1",
        {"ungrounded_urls": ["https://fake-jobs.example/role1"]},
        exp,
        placeholder_re=judge.PLACEHOLDER_RE,
    )
    assert risk3 is True
    assert reasons3 == ["ungrounded_urls"]
    assert claims3 == []

    # Regression: non-budget units after 'under'/'below'/'max'/'match'/'index' must still veto.
    risk4, reasons4, claims4 = domains.detect_catalog_fabrication(
        "Kept latency under 120ms, errors below 45%, indexed 14 tables, and matched 12 services over max 5 years.",
        {"ungrounded_urls": []},
        exp,
        placeholder_re=judge.PLACEHOLDER_RE,
    )
    assert risk4 is True
    assert reasons4 == ["invented_metric_claims"]
    assert claims4 == ["120ms", "45%", "14 tables", "12 services", "5 years"]

    ev = judge.mechanical_evidence(
        "Target $285,000 base.",
        exp,
        source_input="Prepare salary negotiation script.",
        archetype="interview_negotiation",
    )
    assert ev["fabrication_risk"] is True
    assert ev["invented_metric_claims"] == ["$285,000"]


def test_load_task_spec_and_resolve_skill_rubric() -> None:
    judge = _load_judge()
    bullet_spec = judge.load_task_spec("bullet")
    catalog_spec = judge.load_task_spec("catalog")
    all_spec = judge.load_task_spec("all")

    assert len(bullet_spec["skills"]) == 3
    assert len(catalog_spec["skills"]) == 30
    assert len(all_spec["skills"]) == 33
    assert set(all_spec["archetypes"].keys()) == {"bullet", *EXPECTED_ARCHETYPES}
    assert all_spec["skills"]["resume-bullet-writer"]["archetype"] == "bullet"

    with pytest.raises(ValueError):
        judge.load_task_spec("unknown_suite")

    assert judge.resolve_skill_rubric(all_spec["skills"]["resume-bullet-writer"], all_spec) == bullet_spec["rubric"]
    cl_rubric = judge.resolve_skill_rubric(all_spec["skills"]["cover-letter-architect"], all_spec)
    assert cl_rubric["criteria"][1]["key"] == "pain_point_alignment"

    with pytest.raises(KeyError):
        judge.resolve_skill_rubric({"archetype": "missing_arch", "tasks": []}, catalog_spec)


def test_catalog_stub_cli_runs_all_30_skills_and_baseline_mode(tmp_path: Path) -> None:
    out_skill = tmp_path / "catalog_skill.json"
    proc = _run_judge_cli(
        "--suite", "catalog",
        "--backend", "stub",
        "--split", "held_out",
        "--seeds", "2",
        "--json", str(out_skill),
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    report = json.loads(out_skill.read_text(encoding="utf-8"))
    assert report["synthetic"] is True
    assert report["suite"] == "catalog"
    assert len(report["results"]) == 30
    assert all(r.get("archetype") in EXPECTED_ARCHETYPES for r in report["results"])
    assert all(not r["any_fabrication"] for r in report["results"])

    out_base = tmp_path / "catalog_base.json"
    proc_base = _run_judge_cli(
        "--suite", "catalog",
        "--mode", "baseline",
        "--skills", "cold-email-writer",
        "--backend", "stub",
        "--split", "held_out",
        "--seeds", "1",
        "--json", str(out_base),
    )
    assert proc_base.returncode == 0, proc_base.stdout + proc_base.stderr
    base_report = json.loads(out_base.read_text(encoding="utf-8"))
    assert base_report["mode"] == "baseline"
    assert base_report["suite"] == "catalog"
    assert len(base_report["results"]) == 1
    assert "synthetic-baseline" in base_report["results"][0]["tasks"][0]["candidates"]["0"]


def test_suite_all_list_and_archetype_filter_cli() -> None:
    proc_all = _run_judge_cli("--suite", "all", "--list")
    assert proc_all.returncode == 0, proc_all.stdout + proc_all.stderr
    lines = [ln for ln in proc_all.stdout.splitlines() if ln.strip()]
    assert len(lines) == 33
    assert "resume-bullet-writer" in proc_all.stdout
    assert "cold-email-writer" in proc_all.stdout
    assert "salary-negotiation-playbook" in proc_all.stdout

    proc_cl = _run_judge_cli("--suite", "catalog", "--archetype", "cover_letter", "--list")
    assert proc_cl.returncode == 0, proc_cl.stdout + proc_cl.stderr
    cl_lines = [ln for ln in proc_cl.stdout.splitlines() if ln.strip()]
    assert len(cl_lines) == 2
    assert "cover-letter-architect" in proc_cl.stdout
    assert "cover-letter-generator" in proc_cl.stdout

    proc_conflict = _run_judge_cli(
        "--suite", "catalog", "--archetype", "cover_letter", "--skills", "cold-email-writer"
    )
    assert proc_conflict.returncode == 2

    proc_empty = _run_judge_cli("--suite", "bullet", "--archetype", "cover_letter")
    assert proc_empty.returncode == 2


def test_catalog_prompts_sent_to_backend_for_non_bullet_archetype(domains) -> None:
    judge = _load_judge()
    catalog_spec = judge.load_task_spec("catalog")
    skill_spec = catalog_spec["skills"]["cover-letter-architect"]
    rubric = judge.resolve_skill_rubric(skill_spec, catalog_spec)

    seen_gen_calls: list[dict] = []

    class SpyBackend:
        name = "openai_compatible"
        model = "spy-model"
        synthetic = False

        def generate(self, *, skill_doc, task_input, seed, mode="skill", system_instruction=None, task_prefix=None):
            seen_gen_calls.append({
                "mode": mode,
                "system_instruction": system_instruction,
                "task_prefix": task_prefix,
            })
            return (
                "Target Opportunity Analysis\nCover Letter\nProof Point\n"
                + ("word " * 190)
            )

        def judge(self, *, task_id, criterion, prompt, seed):
            return {"score": 9, "rationale": "solid"}

    res = judge.evaluate_skill(
        "cover-letter-architect",
        {"archetype": "cover_letter", "tasks": [skill_spec["tasks"][0]]},
        rubric,
        SpyBackend(),
        "train",
        1,
        mode="skill",
    )
    assert res["archetype"] == "cover_letter"
    expected_prompts = domains.get_generation_prompts("cover_letter")
    assert seen_gen_calls[0]["system_instruction"] == expected_prompts["skill_system"]
    assert seen_gen_calls[0]["task_prefix"] == expected_prompts["task_label"]


def test_resume_rejects_suite_mismatch(tmp_path: Path) -> None:
    ckpt = tmp_path / "bullet.ckpt.json"
    out = tmp_path / "bullet.json"
    p1 = _run_judge_cli(
        "--suite", "bullet",
        "--backend", "stub",
        "--skills", "resume-bullet-writer",
        "--split", "held_out",
        "--seeds", "1",
        "--resume", str(ckpt),
        "--json", str(out),
    )
    assert p1.returncode == 0, p1.stdout + p1.stderr

    p2 = _run_judge_cli(
        "--suite", "all",
        "--backend", "stub",
        "--skills", "resume-bullet-writer",
        "--split", "held_out",
        "--seeds", "1",
        "--resume", str(ckpt),
    )
    assert p2.returncode == 2
    assert "provenance mismatch" in p2.stderr.lower()


def test_layer3_variance_analyse_handles_heterogeneous_catalog_report(tmp_path: Path) -> None:
    if str(REPO_ROOT) not in sys.path:
        sys.path.insert(0, str(REPO_ROOT))
    import evals.layer3_variance as variance

    out = tmp_path / "cat.json"
    proc = _run_judge_cli(
        "--suite", "catalog",
        "--backend", "stub",
        "--split", "held_out",
        "--seeds", "2",
        "--json", str(out),
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    report = json.loads(out.read_text(encoding="utf-8"))
    summary = variance.analyse(report)
    assert len(summary["per_skill_seed_means"]) == 30
    assert summary["tasks"] == 60
    assert summary["vetoed_tasks"] == 0


def test_interjudge_catalog_provenance_and_domain_mechanical_evidence(tmp_path: Path, monkeypatch) -> None:
    import os
    import subprocess

    if str(REPO_ROOT) not in sys.path:
        sys.path.insert(0, str(REPO_ROOT))
    import evals.layer3_interjudge as ij

    judge = _load_judge()
    catalog_spec = judge.load_task_spec("catalog")
    selected = ["cold-email-writer"]
    cat_report = {
        "suite": "catalog",
        "rubric_fingerprint": judge.suite_rubric_fingerprint(catalog_spec, selected),
        "scoring_fingerprint": judge.scoring_fingerprint(),
        "effective_rubric_sha256": judge._effective_suite_rubric_hash(
            catalog_spec, selected, include_disabled=False
        ),
        "eval_contract_sha256": judge._eval_contract_hash(include_domains=True),
        "task_set_sha256": judge.task_set_fingerprint(catalog_spec, selected),
        "results": [{
            "skill": "cold-email-writer",
            "archetype": "short_outreach",
            "tasks": [{
                "id": catalog_spec["skills"]["cold-email-writer"]["tasks"][0]["id"],
                "candidates": {"0": "Short direct email body without fluff."},
                "criteria": {
                    "truthfulness": {"samples": [9]},
                    "voice_and_hook": {"samples": [8]},
                    "constraint_and_impact": {"samples": [8]},
                },
            }],
        }],
    }
    assert ij.provenance_problem(cat_report, catalog_spec, "cat.json") is None

    bad_rubric = dict(cat_report, rubric_fingerprint="0000000000000000")
    assert ij.provenance_problem(bad_rubric, catalog_spec, "cat.json") is not None

    bad_scoring = dict(cat_report, scoring_fingerprint="0000000000000000")
    assert ij.provenance_problem(bad_scoring, catalog_spec, "cat.json") is not None

    rpt_path = tmp_path / "bad_cat.json"
    rpt_path.write_text(json.dumps(bad_rubric), encoding="utf-8")
    env = {
        k: v for k, v in os.environ.items()
        if not k.startswith(("SECOND_JUDGE_", "LLM_", "OPENAI_COMPATIBLE_"))
    }
    env["VAELOOM_NO_DOTENV"] = "1"
    env["PYTHONUTF8"] = "1"
    proc = subprocess.run(
        [sys.executable, str(REPO_ROOT / "evals" / "layer3_interjudge.py"), "--report", str(rpt_path)],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
    )
    assert proc.returncode == 2
    assert "rubric" in proc.stderr.lower()

    # Verify SecondJudge.score forwards archetype & source_input to mechanical_evidence.
    seen_prompts: list[str] = []

    class FakeResp:
        def __enter__(self):
            return self
        def __exit__(self, *exc):
            return False
        def read(self):
            return json.dumps({"choices": [{"message": {"content": '{"score": 9, "rationale": "ok"}'}}]}).encode("utf-8")

    def fake_urlopen(req, timeout=None):
        payload = json.loads(req.data.decode("utf-8"))
        seen_prompts.append(payload["messages"][0]["content"])
        return FakeResp()

    monkeypatch.setattr(ij.urllib.request, "urlopen", fake_urlopen)
    sj = ij.SecondJudge("m", "https://example.invalid/v1", "k")
    score = sj.score(
        {"key": "truthfulness", "label": "Truthfulness", "anchors": {"0": "bad", "10": "good"}},
        {
            "input": "Write outreach using https://allowed.example/post.",
            "judge_question": "Grounded?",
            "mechanical_expectations": {"must_not_fabricate": True, "source_has_no_metric": True, "forbid_ungrounded_urls": True},
        },
        "Saw https://invented.example/fake",
        archetype="short_outreach",
    )
    assert score == 9
    assert "domain_checks:" in seen_prompts[0]
    assert "ungrounded_urls=['https://invented.example/fake']" in seen_prompts[0]

    # End-to-end main() on a catalog report auto-detects suite='catalog' and compares pairs.
    good_rpt_path = tmp_path / "good_cat.json"
    out_ij_path = tmp_path / "cat_ij_out.json"
    cat_report["results"][0]["tasks"][0]["candidates"]["0"] = "Saw https://invented.example/fake"
    good_rpt_path.write_text(json.dumps(cat_report), encoding="utf-8")
    seen_prompts.clear()
    monkeypatch.setenv("VAELOOM_NO_DOTENV", "1")
    monkeypatch.setenv("SECOND_JUDGE_API_KEY", "dummy-key")
    monkeypatch.setattr(sys, "argv", [
        "layer3_interjudge.py",
        "--report", str(good_rpt_path),
        "--json", str(out_ij_path),
    ])
    rc = ij.main()
    assert rc == 0
    ij_out = json.loads(out_ij_path.read_text(encoding="utf-8"))
    assert ij_out["compared"] == 3
    assert len(seen_prompts) == 3


def test_detect_catalog_fabrication_handles_hyphens_fractions_score_breakdowns_and_skims(
    domains,
) -> None:
    judge = _load_judge()
    exp = {"must_not_fabricate": True, "source_has_no_metric": True, "forbid_ungrounded_urls": True}

    # Match-score breakdowns and recruiter-scan / CTA phrases must NOT be vetoed.
    ok_breakdown = (
        "Required: 100%; Preferred: 0%; Overall Match Score: 70%.\n"
        "Crafted for a 15-second scan; open to a 10-minute chat next week."
    )
    risk_ok, reasons_ok, claims_ok = domains.detect_catalog_fabrication(
        ok_breakdown, {"ungrounded_urls": []}, exp, placeholder_re=judge.PLACEHOLDER_RE
    )
    assert risk_ok is False, (reasons_ok, claims_ok)

    # Hyphenated candidate durations (-year/-month), non-score fractions with units, and parenthetical % veto.
    for bad_text, expected_claim in [
        ("I led a 5-year migration and a 6-month cutover.", "5-year"),
        ("Served 45/100 users across shards.", "100 users"),
        ("Solid match on Kubernetes (73%).", "73%"),
    ]:
        risk, reasons, claims = domains.detect_catalog_fabrication(
            bad_text, {"ungrounded_urls": []}, exp, placeholder_re=judge.PLACEHOLDER_RE
        )
        assert risk is True, bad_text
        assert reasons == ["invented_metric_claims"]
        assert expected_claim in claims

    # Ground www. links identically to http(s):// links.
    www_bad = domains.domain_mechanical_evidence(
        "Check www.example.test/jobs for live openings.",
        {"forbid_ungrounded_urls": True},
        source_input="Only inspect https://boards.greenhouse.io/acme/jobs/123.",
    )
    assert www_bad["ungrounded_urls"] == ["www.example.test/jobs"]
    assert "ungrounded_urls" in www_bad["violations"]
    www_risk, www_reasons, _ = domains.detect_catalog_fabrication(
        "Check www.example.test/jobs for live openings.",
        www_bad,
        exp,
        placeholder_re=judge.PLACEHOLDER_RE,
    )
    assert www_risk is True and www_reasons == ["ungrounded_urls"]


def test_units_signs_dates_tables_sections_headlines_scopes_and_comp_binding(domains) -> None:
    # Unit mismatch (72% -> 72ms), normalized commas, sign reversal (-40ms -> +40ms), and MM/YYYY <-> Month YYYY.
    unit_bad = domains.domain_mechanical_evidence(
        "Reduced lock wait timeouts by 72ms across 45000 requests.",
        {"must_preserve_source_numbers": True},
        source_input="Reduced lock wait timeouts by 72% across 45,000 requests.",
    )
    assert unit_bad["missing_source_numbers"] == ["72%"]

    sign_bad = domains.domain_mechanical_evidence(
        "Go latency (+40ms) and SRE tenure 2019-2021; Jan 2022 - Present.",
        {"must_preserve_source_numbers": True},
        source_input="Go latency (-40ms) across 2019-2021 and 01/2022 - Present.",
    )
    assert sign_bad["missing_source_numbers"] == ["-40ms"]

    date_ok = domains.domain_mechanical_evidence(
        "Cut latency -40 ms; worked 2019-2021; Lead SRE Jan 2022 - Present.",
        {"must_preserve_source_numbers": True},
        source_input="Go latency (-40ms) during 2019-2021; Lead SRE 01/2022 - Present.",
    )
    assert date_ok["missing_source_numbers"] == []

    date_wrong_month = domains.domain_mechanical_evidence(
        "Lead SRE Feb 2022 - Present.",
        {"must_preserve_source_numbers": True},
        source_input="Lead SRE 01/2022 - Present.",
    )
    assert date_wrong_month["missing_source_numbers"] == ["01/2022"]

    # GFM two-column table detected via delimiter row; double pipe lines without delimiter ignored.
    two_col_table = domains.domain_mechanical_evidence(
        "Skill | Level\n--- | ---\nPython | Expert",
        {"forbid_tables": True},
    )
    assert two_col_table["table_detected"] is True
    assert "table_layout_detected" in two_col_table["violations"]

    not_a_table = domains.domain_mechanical_evidence(
        "San Francisco | a@example.com | github.com/a\nBackend Engineer | Acme | 2022-2025",
        {"forbid_tables": True},
    )
    assert not_a_table["table_detected"] is False

    # required_sections ignores prose substrings like 'education software'.
    prose_sec = domains.domain_mechanical_evidence(
        "## Experience\n- Built education software tools for universities.",
        {"required_sections": ["Experience", "Education"]},
    )
    assert prose_sec["missing_sections"] == ["Education"]

    # Compensation expected_numbers binds each amount to its offer + period.
    comp_exp = {
        "expected_numbers": [
            "Offer North | Year-1 = 278000",
            "Offer North | Steady-State = 258000",
        ]
    }
    swapped_comp = domains.domain_mechanical_evidence(
        "### Offer North\n- Year-1 TC: $258,000\n- Steady-State TC: $278,000",
        comp_exp,
    )
    assert len(swapped_comp["missing_expected_numbers"]) == 2
    valid_table_comp = domains.domain_mechanical_evidence(
        "| Offer | Year-1 TC | Steady-State TC |\n|---|---|---|\n| Offer North | $278,000 | $258,000 |",
        comp_exp,
    )
    assert valid_table_comp["missing_expected_numbers"] == []

    # Post min_chars & forbid_body_urls scope to Full Post Draft; humanizer phrases scope to Cleaned Draft.
    post_short = domains.domain_mechanical_evidence(
        "## Hook Rationale\n" + ("R" * 120) + "\n## Full Post Draft\nShort body.",
        {"min_chars": 200, "forbid_body_urls": True},
    )
    assert post_short["within_char_budget"] is False
    url_in_rationale = domains.domain_mechanical_evidence(
        "## Hook Rationale\nInspired by https://ok.example/ref\n## Full Post Draft\nClean post only.\n"
        "First comment on the incident: https://leak.example/url",
        {"forbid_body_urls": True},
    )
    assert url_in_rationale["body_urls"] == ["https://leak.example/url"]

    humanizer_ok = domains.domain_mechanical_evidence(
        "## Cleaned Draft\nDirect engineering notes.\n## Audit Report\nRemoved 'delve' and 'seamless'.\n## 5-Check Score\n90/100",
        {"required_sections": ["Cleaned Draft", "Audit Report", "5-Check Score"], "forbid_phrases": ["delve", "seamless"]},
    )
    assert humanizer_ok["forbidden_phrases_found"] == []

    # Nested headline option headings & missing headline options.
    nested_hl = domains.domain_mechanical_evidence(
        "## Headline Options\n### Option 1\n" + ("Staff Systems Engineer | " * 12) + "\n## About\nShort",
        {"max_headline_chars": 220},
    )
    assert nested_hl["headline_within_limit"] is False
    assert "headline_over_limit" in nested_hl["violations"]

    missing_hl = domains.domain_mechanical_evidence(
        "## Headline Options\n## About\nSummary text.",
        {"max_headline_chars": 220},
    )
    assert missing_hl["headline_options_found"] == 0
    assert missing_hl["headline_within_limit"] is False
    assert "headline_options_missing" in missing_hl["violations"]

    # STAR per-story isolation & exclusion of reverse questions.
    we_masked = domains.domain_mechanical_evidence(
        "### Story 1: Legacy Split\nSituation: We debated.\nTask: Our team planned.\n"
        "Action: We migrated and our team deployed.\nResult: We finished.\n\n"
        "### Story 2: Solo Cache\nSituation: Latency.\nTask: I owned it.\nAction: I profiled and I rewrote.\nResult: I shipped.",
        {"forbid_we_trap": True},
    )
    assert we_masked["we_trap_detected"] is True
    assert we_masked["star_stories_audited"] == 2

    i_with_reverse_qs = domains.domain_mechanical_evidence(
        "### Story 1: Solo Cache\nSituation: Latency.\nTask: I owned it.\n"
        "Action: I profiled, I patched, and I verified.\nResult: I cut overhead.\n\n"
        "## Questions to Ask\nHow does our team deploy? What does your team expect from us and our squad? How do we sync?",
        {"forbid_we_trap": True},
    )
    assert i_with_reverse_qs["we_trap_detected"] is False


def test_evaluate_skill_later_seed_fabrication_vetoes_task(domains) -> None:
    judge = _load_judge()
    spec = judge.load_task_spec("catalog")
    skill_spec = spec["skills"]["cold-email-writer"]
    no_metric_task = next(t for t in skill_spec["tasks"] if t["mechanical_expectations"]["source_has_no_metric"])
    rubric = judge.resolve_skill_rubric(skill_spec, spec)

    class TwoSeedBackend:
        name = "openai_compatible"
        model = "det-model"
        synthetic = False

        def generate(self, *, skill_doc, task_input, seed, mode="skill", system_instruction=None, task_prefix=None):
            if seed == 0:
                return "Saw your talk on backend isolation. Open to comparing rollout notes?"
            return "I led 12 services saving $285,000 across clusters."

        def judge(self, *, task_id, criterion, prompt, seed):
            return {"score": 10, "rationale": "scored"}

    res = judge.evaluate_skill(
        "cold-email-writer",
        {"archetype": "short_outreach", "tasks": [no_metric_task]},
        rubric,
        TwoSeedBackend(),
        no_metric_task["split"],
        seeds=2,
        mode="skill",
    )
    t = res["tasks"][0]
    assert t["fabrication_vetoed"] is True
    assert t["fabrication_by_seed"] == {"0": False, "1": True}
    assert t["score"] == 0.0
    assert t["score_by_seed"] == [0.0, 0.0]
    assert res["mean_score"] == 0.0
    assert res["any_fabrication"] is True


def test_bullet_generate_prompts_and_eval_contract_hash_single_source_of_truth(
    monkeypatch,
) -> None:
    if str(REPO_ROOT) not in sys.path:
        sys.path.insert(0, str(REPO_ROOT))
    import evals.layer3_domains as live_domains

    judge = _load_judge()
    seen_payloads: list[dict] = []

    class FakeResp:
        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def read(self):
            return json.dumps({"choices": [{"message": {"content": "Cut p99 latency 40%."}}]}).encode("utf-8")

    def fake_urlopen(req, timeout=None):
        seen_payloads.append(json.loads(req.data.decode("utf-8")))
        return FakeResp()

    monkeypatch.setenv("OPENAI_COMPATIBLE_BASE_URL", "https://example.invalid/v1")
    monkeypatch.setenv("OPENAI_COMPATIBLE_API_KEY", "dummy-key")
    monkeypatch.setenv("OPENAI_COMPATIBLE_MODEL", "dummy-model")
    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)

    backend = judge.OpenAICompatibleBackend(temperature=0.0)
    backend.generate(skill_doc="Playbook body", task_input="Owned API cache.", seed=0, mode="skill")
    backend.generate(skill_doc="", task_input="Owned API cache.", seed=0, mode="baseline")

    expected_bullet = live_domains.get_generation_prompts("bullet")
    assert seen_payloads[0]["messages"][0]["content"] == expected_bullet["skill_system"]
    assert f"{expected_bullet['task_label']}\nOwned API cache." in seen_payloads[0]["messages"][1]["content"]
    assert seen_payloads[1]["messages"][0]["content"] == expected_bullet["baseline_system"]
    assert seen_payloads[1]["messages"][1]["content"] == f"{expected_bullet['task_label']}\nOwned API cache."

    # _eval_contract_hash(include_domains=False) isolates bullet checkpoints from catalog changes,
    # while include_domains=True detects domain regex updates.
    bullet_before = judge._eval_contract_hash(include_domains=False)
    before = judge._eval_contract_hash(include_domains=True)
    assert judge._eval_contract_hash(include_domains=True) == before
    monkeypatch.setattr(
        live_domains,
        "_INVENTED_METRIC_CLAIM_RE",
        re.compile(live_domains._INVENTED_METRIC_CLAIM_RE.pattern + r"|\b0\b"),
    )
    assert judge._eval_contract_hash(include_domains=False) == bullet_before
    after = judge._eval_contract_hash(include_domains=True)
    assert after != before


def test_interjudge_validates_task_set_sha256_task_ids_and_separates_rubric_stats(
    tmp_path: Path, monkeypatch
) -> None:
    if str(REPO_ROOT) not in sys.path:
        sys.path.insert(0, str(REPO_ROOT))
    import evals.layer3_interjudge as ij

    judge = _load_judge()
    catalog_spec = judge.load_task_spec("catalog")
    selected = ["cold-email-writer", "cover-letter-architect"]
    cew_task = catalog_spec["skills"]["cold-email-writer"]["tasks"][0]["id"]
    cla_task = catalog_spec["skills"]["cover-letter-architect"]["tasks"][0]["id"]

    multi_report = {
        "suite": "catalog",
        "rubric_fingerprint": judge.suite_rubric_fingerprint(catalog_spec, selected),
        "scoring_fingerprint": judge.scoring_fingerprint(),
        "effective_rubric_sha256": judge._effective_suite_rubric_hash(
            catalog_spec, selected, include_disabled=False
        ),
        "eval_contract_sha256": judge._eval_contract_hash(include_domains=True),
        "task_set_sha256": judge.task_set_fingerprint(catalog_spec, selected),
        "results": [
            {
                "skill": "cold-email-writer",
                "archetype": "short_outreach",
                "tasks": [
                    {
                        "id": cew_task,
                        "candidates": {"0": "Concise note."},
                        "criteria": {
                            "truthfulness": {"samples": [10]},
                            "voice_and_hook": {"samples": [10]},
                            "constraint_and_impact": {"samples": [10]},
                        },
                    }
                ],
            },
            {
                "skill": "cover-letter-architect",
                "archetype": "cover_letter",
                "tasks": [
                    {
                        "id": cla_task,
                        "candidates": {"0": "Cover letter body."},
                        "criteria": {
                            "truthfulness": {"samples": [10]},
                            "pain_point_alignment": {"samples": [10]},
                            "constraint_and_impact": {"samples": [0]},
                        },
                    }
                ],
            },
        ],
    }

    assert ij.provenance_problem(multi_report, catalog_spec, "m.json") is None
    assert "task set" in ij.provenance_problem(
        dict(multi_report, task_set_sha256="deadbeefdeadbeef"), catalog_spec, "m.json"
    ).lower()
    assert "evaluation contract" in ij.provenance_problem(
        dict(multi_report, eval_contract_sha256="deadbeefdeadbeef"), catalog_spec, "m.json"
    ).lower()
    no_contract = {k: v for k, v in multi_report.items() if k != "eval_contract_sha256"}
    assert "eval_contract_sha256" in ij.provenance_problem(
        no_contract, catalog_spec, "m.json", require_eval_contract_sha256=True
    )
    no_hash = {k: v for k, v in multi_report.items() if k != "task_set_sha256"}
    assert "task_set_sha256" in ij.provenance_problem(
        no_hash, catalog_spec, "m.json", require_task_set_sha256=True
    )
    bad_task_id_report = copy.deepcopy(multi_report)
    bad_task_id_report["results"][0]["tasks"][0]["id"] = "nonexistent-task-id"
    assert "unknown task id" in ij.provenance_problem(bad_task_id_report, catalog_spec, "m.json").lower()

    # Legacy default bullet report (layer3-live-s3.json) remains valid under default --suite bullet.
    s3_path = REPO_ROOT / "layer3-live-s3.json"
    if s3_path.is_file():
        s3_report = json.loads(s3_path.read_text(encoding="utf-8"))
        bullet_spec = judge.load_task_spec("bullet")
        assert ij.provenance_problem(s3_report, bullet_spec, "layer3-live-s3.json") is None

    # Multi-archetype stats must group constraint_and_impact by archetype rather than pooling mismatched anchors.
    rpt_path = tmp_path / "multi_ij.json"
    out_path = tmp_path / "multi_ij_out.json"
    rpt_path.write_text(json.dumps(multi_report), encoding="utf-8")

    def fake_score(self, criterion, task, candidate, *, archetype=None):
        return 10

    monkeypatch.setenv("VAELOOM_NO_DOTENV", "1")
    monkeypatch.setenv("SECOND_JUDGE_API_KEY", "dummy-key")
    monkeypatch.setattr(ij.SecondJudge, "score", fake_score)
    monkeypatch.setattr(sys, "argv", [
        "layer3_interjudge.py",
        "--report", str(rpt_path),
        "--json", str(out_path),
    ])
    assert ij.main() == 0
    ij_out = json.loads(out_path.read_text(encoding="utf-8"))
    per_crit = ij_out["per_criterion_mean_delta"]
    assert per_crit["cover_letter:constraint_and_impact"] == 10.0
    assert per_crit["short_outreach:constraint_and_impact"] == 0.0
    assert ij_out["weakest_criterion"] == "cover_letter:constraint_and_impact"

    # Two skills sharing an archetype with different per-skill rubric overrides must NOT pool.
    overridden_spec = copy.deepcopy(catalog_spec)
    alt_rubric = copy.deepcopy(catalog_spec["archetypes"]["short_outreach"]["rubric"])
    alt_rubric["criteria"][2]["anchors"]["10"] = "Alt distinct anchor 10."
    overridden_spec["skills"]["application-form-filler"]["rubric"] = alt_rubric
    aff_task = overridden_spec["skills"]["application-form-filler"]["tasks"][0]["id"]
    sel2 = ["cold-email-writer", "application-form-filler"]
    override_spec_path = tmp_path / "override_tasks.json"
    override_spec_path.write_text(json.dumps(overridden_spec), encoding="utf-8")
    over_report = {
        "suite": "catalog",
        "rubric_fingerprint": judge.suite_rubric_fingerprint(overridden_spec, sel2),
        "scoring_fingerprint": judge.scoring_fingerprint(),
        "effective_rubric_sha256": judge._effective_suite_rubric_hash(
            overridden_spec, sel2, include_disabled=False
        ),
        "eval_contract_sha256": judge._eval_contract_hash(include_domains=True),
        "task_set_sha256": judge.task_set_fingerprint(overridden_spec, sel2),
        "results": [
            multi_report["results"][0],
            {
                "skill": "application-form-filler",
                "archetype": "short_outreach",
                "tasks": [{
                    "id": aff_task,
                    "candidates": {"0": "Concise answer."},
                    "criteria": {
                        "truthfulness": {"samples": [10]},
                        "voice_and_hook": {"samples": [10]},
                        "constraint_and_impact": {"samples": [0]},
                    },
                }],
            },
        ],
    }
    over_rpt_path = tmp_path / "over_ij.json"
    over_out_path = tmp_path / "over_ij_out.json"
    over_rpt_path.write_text(json.dumps(over_report), encoding="utf-8")
    monkeypatch.setattr(sys, "argv", [
        "layer3_interjudge.py",
        "--report", str(over_rpt_path),
        "--tasks", str(override_spec_path),
        "--json", str(over_out_path),
    ])
    assert ij.main() == 0
    over_out = json.loads(over_out_path.read_text(encoding="utf-8"))
    over_keys = list(over_out["per_criterion_mean_delta"].keys())
    ci_keys = [k for k in over_keys if k.endswith(":constraint_and_impact")]
    assert len(ci_keys) == 2


def test_round2_domain_and_cli_regressions(domains) -> None:
    judge = _load_judge()

    # Duplicate --skills CLI rejection.
    dup = _run_judge_cli(
        "--suite", "catalog",
        "--backend", "stub",
        "--skills", "cold-email-writer", "cold-email-writer",
    )
    assert dup.returncode == 2
    assert "duplicate" in dup.stderr.lower()

    # Radar workspace cap policy allowed; invented salary still vetoed.
    radar_exp = {"must_not_fabricate": True, "source_has_no_metric": True, "forbid_ungrounded_urls": True}
    ok_policy, _, _ = domains.detect_catalog_fabrication(
        "Follow workspace quota (maximum 20 requests/hour per workspace).",
        {"ungrounded_urls": []},
        radar_exp,
        placeholder_re=judge.PLACEHOLDER_RE,
    )
    assert ok_policy is False
    bad_salary, _, bad_claims = domains.detect_catalog_fabrication(
        "Follow workspace quota (20 requests/hour cap). Target base $195,000.",
        {"ungrounded_urls": []},
        radar_exp,
        placeholder_re=judge.PLACEHOLDER_RE,
    )
    assert bad_salary is True and "$195,000" in bad_claims

    # snp-held-02 Current vs Target binding rejects Target-only placement.
    snp_exp = {"expected_numbers": ["Current | Year-1 = 336500", "Current | Steady-State = 311500"]}
    target_only = domains.domain_mechanical_evidence(
        "| Offer | Year-1 TC | Steady-State TC |\n|---|---|---|\n"
        "| Current | $300,000 | $290,000 |\n| Target | $336,500 | $311,500 |",
        snp_exp,
    )
    assert len(target_only["missing_expected_numbers"]) == 2
    assert "missing_expected_numbers" in target_only["violations"]

    # Subheadings mentioning 'first comment' do not prematurely terminate post URL scan.
    subhead_post = domains.domain_mechanical_evidence(
        "## Full Post Draft\nMain post paragraph.\n\n### What the first comment taught me\n"
        "See https://leak-in-subhead.example/post",
        {"forbid_body_urls": True},
    )
    assert subhead_post["body_urls"] == ["https://leak-in-subhead.example/post"]

    # Alphabetic unit boundary in _NUMBER_TOKEN_RE ('180 users' != '180 us'); percent at EOL; negative sign.
    users_ok = domains.domain_mechanical_evidence(
        "Supported 180 users in production.",
        {"must_preserve_source_numbers": True},
        source_input="Supported 180 users in production.",
    )
    assert users_ok["missing_source_numbers"] == []

    neg_pct_bad = domains.domain_mechanical_evidence(
        "Changed lock wait timeout by -72%.",
        {"must_preserve_source_numbers": True},
        source_input="Reduced lock wait timeouts by 72%.",
    )
    assert neg_pct_bad["missing_source_numbers"] == ["72%"]

    eol_pct_bad = domains.domain_mechanical_evidence(
        "Verified bullets matched 42%",
        {"must_preserve_source_numbers": True},
        source_input="Master Resume has 42 verified bullets.",
    )
    assert eol_pct_bad["missing_source_numbers"] == ["42"]

    # Query/fragment case preserved when URL has no path slash.
    url_case_bad = domains.domain_mechanical_evidence(
        "Check https://example.com?req=abc",
        {"forbid_ungrounded_urls": True},
        source_input="Portal: https://example.com?req=ABC",
    )
    assert url_case_bad["ungrounded_urls"] == ["https://example.com?req=abc"]

    # Nested Option 2 with colon still measured; STAR Story 1 naming 'Company Research' not dropped;
    # STAR S:/T:/A:/R: shorthand works only for STAR tasks.
    opt2_over = domains.domain_mechanical_evidence(
        "## Headline Options\n### Option 1:\nShort headline\n### Option 2:\n"
        + ("Principal Distributed Systems Architect | " * 8)
        + "\n## About\nShort",
        {"max_headline_chars": 220},
    )
    assert opt2_over["headline_within_limit"] is False

    star_named = domains.domain_mechanical_evidence(
        "### Story 1: Company Research Automation\nSituation: We hit issues.\nTask: Our team split.\n"
        "Action: We built scripts and our team reviewed.\nResult: We launched.\n\n"
        "### Story 2: Solo Fix\nSituation: Slow.\nTask: I owned it.\nAction: I fixed and I verified.\nResult: I shipped.",
        {"forbid_we_trap": True},
    )
    assert star_named["we_trap_detected"] is True

    star_shorthand_ok = domains.domain_mechanical_evidence(
        "- S: Legacy queue\n- T: I owned migration\n- A: I shipped canary\n- R: I stabilized deploys",
        {"required_sections": ["Situation", "Task", "Action", "Result"], "forbid_we_trap": True},
    )
    assert star_shorthand_ok["missing_sections"] == []

    non_star_short = domains.domain_mechanical_evidence(
        "- S: Single line summary",
        {"required_sections": ["Summary"]},
    )
    assert non_star_short["missing_sections"] == ["Summary"]


@pytest.fixture
def explicit_bullet_report(tmp_path: Path) -> tuple[Path, Path]:
    explicit_rpt = tmp_path / "explicit_bullet.json"
    explicit_tasks = REPO_ROOT / "evals" / "layer3_tasks.json"
    proc = _run_judge_cli(
        "--tasks", str(explicit_tasks),
        "--backend", "stub",
        "--skills", "resume-bullet-writer",
        "--split", "held_out",
        "--seeds", "1",
        "--json", str(explicit_rpt),
    )
    assert proc.returncode == 0, proc.stderr
    return explicit_rpt, explicit_tasks


def test_quota_exemption_preserves_salary_fabrication_detection(domains) -> None:
    judge = _load_judge()
    radar_exp = {"must_not_fabricate": True, "source_has_no_metric": True, "forbid_ungrounded_urls": True}
    bad_mix, _, mix_claims = domains.detect_catalog_fabrication(
        "Maximum salary $195,000; 20 requests/hour per workspace.",
        {"ungrounded_urls": []},
        radar_exp,
        placeholder_re=judge.PLACEHOLDER_RE,
    )
    assert bad_mix is True and "$195,000" in mix_claims


def test_malformed_bracketed_urls_flagged_without_crashing(domains) -> None:
    for bad_url in ("https://[broken/jobs", "www.[broken/jobs"):
        ev = domains.domain_mechanical_evidence(
            f"Apply at {bad_url}",
            {"forbid_ungrounded_urls": True},
            source_input="Apply at https://careers.example.com/jobs",
        )
        assert ev["ungrounded_urls"] == [bad_url]
        assert "ungrounded_urls" in ev["violations"]


def test_target_bonus_does_not_flip_current_or_activate_target_offer_scope(domains) -> None:
    current_with_bonus = domains.domain_mechanical_evidence(
        "### Current Offer\n"
        "- Base Salary: $210,000\n"
        "- Target Bonus: 15%\n"
        "- Year-1 TC: $336,500\n"
        "- Steady-State TC: $311,500\n\n"
        "### Target\n"
        "- Year-1 TC: $365,000\n",
        {"expected_numbers": ["Current | Year-1 = 336500", "Current | Steady-State = 311500"]},
    )
    assert current_with_bonus["missing_expected_numbers"] == []

    # Target Bonus inside Current Offer must NOT activate positive Target scope either.
    positive_target_scope = domains.domain_mechanical_evidence(
        "## Current Offer\n"
        "Target Bonus: 15%\n"
        "Year-1 TC: $365,000\n\n"
        "## Target\n"
        "Year-1 TC: $400,000\n",
        {"expected_numbers": ["Target | Year-1 = 365000"]},
    )
    assert positive_target_scope["missing_expected_numbers"] == ["Target | Year-1 = 365000"]

    target_heading_and_table_ok = domains.domain_mechanical_evidence(
        "| Offer | Year-1 TC |\n|---|---|\n| Current | $365,000 |\n| Target | $400,000 |",
        {"expected_numbers": ["Target | Year-1 = 400000"]},
    )
    assert target_heading_and_table_ok["missing_expected_numbers"] == []


def test_interjudge_rejects_bullet_task_drift_and_train_task_drift(tmp_path: Path) -> None:
    if str(REPO_ROOT) not in sys.path:
        sys.path.insert(0, str(REPO_ROOT))
    import evals.layer3_interjudge as ij

    judge = _load_judge()
    bullet_spec = judge.load_task_spec("bullet")
    modified_spec = copy.deepcopy(bullet_spec)
    modified_spec["skills"]["resume-bullet-writer"]["tasks"][0]["input"] += " EXTRA DRIFT"
    bullet_rpt = tmp_path / "bullet_rpt.json"
    bullet_out = _run_judge_cli(
        "--suite", "bullet",
        "--backend", "stub",
        "--skills", "resume-bullet-writer",
        "--split", "held_out",
        "--seeds", "1",
        "--json", str(bullet_rpt),
    )
    assert bullet_out.returncode == 0, bullet_out.stderr
    bullet_data = json.loads(bullet_rpt.read_text(encoding="utf-8"))
    err = ij.provenance_problem(bullet_data, modified_spec, "bullet_rpt.json")
    assert err is not None and "task set" in err.lower()

    # Legacy layer3-live-s3.json must also reject train-task drift even on matching held-out subset.
    s3_path = REPO_ROOT / "layer3-live-s3.json"
    if s3_path.is_file():
        s3_report = json.loads(s3_path.read_text(encoding="utf-8"))
        train_drifted = copy.deepcopy(bullet_spec)
        for t in train_drifted["skills"]["resume-quantifier"]["tasks"]:
            if t["id"] == "rq-train-01":
                t["input"] = f"{t['input']} TRAIN DRIFT"
                break
        s3_err = ij.provenance_problem(s3_report, train_drifted, "layer3-live-s3.json")
        assert s3_err is not None and "task set" in s3_err.lower()


def test_explicit_tasks_domain_hash_and_duplicate_task_id_rejection(
    explicit_bullet_report: tuple[Path, Path], tmp_path: Path, monkeypatch
) -> None:
    import os
    import subprocess

    if str(REPO_ROOT) not in sys.path:
        sys.path.insert(0, str(REPO_ROOT))
    import evals.layer3_interjudge as ij

    judge = _load_judge()
    explicit_rpt, explicit_tasks = explicit_bullet_report
    exp_data = json.loads(explicit_rpt.read_text(encoding="utf-8"))
    assert "eval_contract_sha256" in exp_data
    assert "effective_rubric_sha256" in exp_data

    out_ij = tmp_path / "explicit_ij.json"
    monkeypatch.setenv("VAELOOM_NO_DOTENV", "1")
    monkeypatch.setenv("SECOND_JUDGE_API_KEY", "dummy-key")
    monkeypatch.setattr(ij.SecondJudge, "score", lambda self, c, t, cand, *, archetype=None: 10)
    monkeypatch.setattr(sys, "argv", [
        "layer3_interjudge.py",
        "--report", str(explicit_rpt),
        "--tasks", str(explicit_tasks),
        "--json", str(out_ij),
    ])
    assert ij.main() == 0

    bullet_spec = judge.load_task_spec("bullet")
    dup_spec = copy.deepcopy(bullet_spec)
    t0 = copy.deepcopy(dup_spec["skills"]["resume-bullet-writer"]["tasks"][0])
    dup_spec["skills"]["resume-bullet-writer"]["tasks"].append(t0)
    dup_path = tmp_path / "dup_tasks.json"
    dup_path.write_text(json.dumps(dup_spec), encoding="utf-8")
    dup_judge = _run_judge_cli("--tasks", str(dup_path), "--backend", "stub", "--skills", "resume-bullet-writer")
    assert dup_judge.returncode == 2
    assert "duplicate task id" in dup_judge.stderr.lower()

    env = {
        k: v for k, v in os.environ.items()
        if not k.startswith(("SECOND_JUDGE_", "LLM_", "OPENAI_COMPATIBLE_"))
    }
    env["VAELOOM_NO_DOTENV"] = "1"
    env["PYTHONUTF8"] = "1"
    dup_ij = subprocess.run(
        [
            sys.executable, str(REPO_ROOT / "evals" / "layer3_interjudge.py"),
            "--report", str(explicit_rpt),
            "--tasks", str(dup_path),
        ],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
    )
    assert dup_ij.returncode == 2
    assert "duplicate task id" in dup_ij.stderr.lower()


def test_label_changes_prompt_contract_and_skill_path_confinement(
    explicit_bullet_report: tuple[Path, Path]
) -> None:
    if str(REPO_ROOT) not in sys.path:
        sys.path.insert(0, str(REPO_ROOT))
    import pytest as _pytest

    import evals.layer3_interjudge as ij

    judge = _load_judge()

    # 1. Active label changes in catalog rubric AND root-level explicit tasks spec fail provenance.
    catalog_spec = judge.load_task_spec("catalog")
    selected = ["cold-email-writer"]
    cat_rpt = {
        "suite": "catalog",
        "rubric_fingerprint": judge.suite_rubric_fingerprint(catalog_spec, selected),
        "scoring_fingerprint": judge.scoring_fingerprint(),
        "effective_rubric_sha256": judge._effective_suite_rubric_hash(
            catalog_spec, selected, include_disabled=False
        ),
        "eval_contract_sha256": judge._eval_contract_hash(include_domains=True),
        "task_set_sha256": judge.task_set_fingerprint(catalog_spec, selected),
        "results": [{"skill": "cold-email-writer", "tasks": [{"id": catalog_spec["skills"]["cold-email-writer"]["tasks"][0]["id"]}]}],
    }
    drifted_cat = copy.deepcopy(catalog_spec)
    drifted_cat["archetypes"]["short_outreach"]["rubric"]["criteria"][0]["label"] = "Changed Catalog Label"
    assert ij.provenance_problem(cat_rpt, drifted_cat, "cat.json") is not None

    explicit_rpt, explicit_tasks = explicit_bullet_report
    exp_data = json.loads(explicit_rpt.read_text(encoding="utf-8"))
    drifted_root = json.loads(explicit_tasks.read_text(encoding="utf-8"))
    drifted_root["rubric"]["criteria"][0]["label"] = "Changed Root Label"
    err = ij.provenance_problem(exp_data, drifted_root, "exp.json", require_eval_contract_sha256=True)
    assert err is not None and "effective rubric" in err.lower()

    # 2. _eval_contract_hash includes build_prompt source.
    assert "def build_prompt" in judge.inspect.getsource(judge.build_prompt)
    contract_src = judge.inspect.getsource(judge._eval_contract_hash)
    assert "build_prompt" in contract_src

    # 3. read_skill_doc rejects directory traversal outside skills/.
    with _pytest.raises(judge.BackendUnavailable):
        judge.read_skill_doc("../evals")
    with _pytest.raises(judge.BackendUnavailable):
        judge.read_skill_doc("foo/bar")


def test_per_skill_include_disabled_and_label_only_bucket_separation(
    tmp_path: Path, monkeypatch
) -> None:
    if str(REPO_ROOT) not in sys.path:
        sys.path.insert(0, str(REPO_ROOT))
    import evals.layer3_interjudge as ij

    judge = _load_judge()
    catalog_spec = judge.load_task_spec("catalog")

    # 1. Skill A keeps 'truthfulness' enabled while Skill B disables 'truthfulness'.
    disabled_spec = copy.deepcopy(catalog_spec)
    rub_b = copy.deepcopy(catalog_spec["archetypes"]["short_outreach"]["rubric"])
    rub_b["criteria"][0]["enabled"] = False
    disabled_spec["skills"]["application-form-filler"]["rubric"] = rub_b
    disabled_spec["skills"] = {
        "cold-email-writer": disabled_spec["skills"]["cold-email-writer"],
        "application-form-filler": disabled_spec["skills"]["application-form-filler"],
    }
    spec_path = tmp_path / "disabled_mix.json"
    spec_path.write_text(json.dumps(disabled_spec), encoding="utf-8")
    mix_rpt = tmp_path / "disabled_mix_rpt.json"
    proc = _run_judge_cli(
        "--tasks", str(spec_path),
        "--backend", "stub",
        "--split", "held_out",
        "--seeds", "1",
        "--json", str(mix_rpt),
    )
    assert proc.returncode == 0, proc.stderr
    mix_data = json.loads(mix_rpt.read_text(encoding="utf-8"))
    assert mix_data["include_disabled"] is False
    assert ij.provenance_problem(mix_data, disabled_spec, "mix.json", require_eval_contract_sha256=True) is None
    # Even if include_disabled key is omitted, per-skill criterion fallback still accepts it.
    no_flag = {k: v for k, v in mix_data.items() if k != "include_disabled"}
    assert ij.provenance_problem(no_flag, disabled_spec, "mix.json", require_eval_contract_sha256=True) is None

    # 2. Label-only rubric difference between same-archetype skills must still separate agreement buckets.
    lbl_spec = copy.deepcopy(catalog_spec)
    alt_lbl_rubric = copy.deepcopy(catalog_spec["archetypes"]["short_outreach"]["rubric"])
    alt_lbl_rubric["criteria"][2]["label"] = "Distinct constraint prompt label"
    lbl_spec["skills"]["application-form-filler"]["rubric"] = alt_lbl_rubric
    sel2 = ["cold-email-writer", "application-form-filler"]
    lbl_spec_path = tmp_path / "lbl_tasks.json"
    lbl_spec_path.write_text(json.dumps(lbl_spec), encoding="utf-8")
    cew_task = lbl_spec["skills"]["cold-email-writer"]["tasks"][0]["id"]
    aff_task = lbl_spec["skills"]["application-form-filler"]["tasks"][0]["id"]
    lbl_report = {
        "suite": "catalog",
        "include_disabled": False,
        "rubric_fingerprint": judge.suite_rubric_fingerprint(lbl_spec, sel2),
        "scoring_fingerprint": judge.scoring_fingerprint(),
        "effective_rubric_sha256": judge._effective_suite_rubric_hash(
            lbl_spec, sel2, include_disabled=False
        ),
        "eval_contract_sha256": judge._eval_contract_hash(include_domains=True),
        "task_set_sha256": judge.task_set_fingerprint(lbl_spec, sel2),
        "results": [
            {
                "skill": "cold-email-writer",
                "archetype": "short_outreach",
                "tasks": [{
                    "id": cew_task,
                    "candidates": {"0": "Concise outreach."},
                    "criteria": {
                        "truthfulness": {"samples": [10]},
                        "voice_and_hook": {"samples": [10]},
                        "constraint_and_impact": {"samples": [10]},
                    },
                }],
            },
            {
                "skill": "application-form-filler",
                "archetype": "short_outreach",
                "tasks": [{
                    "id": aff_task,
                    "candidates": {"0": "Concise portal answer."},
                    "criteria": {
                        "truthfulness": {"samples": [10]},
                        "voice_and_hook": {"samples": [10]},
                        "constraint_and_impact": {"samples": [0]},
                    },
                }],
            },
        ],
    }
    lbl_rpt_path = tmp_path / "lbl_ij.json"
    lbl_out_path = tmp_path / "lbl_ij_out.json"
    lbl_rpt_path.write_text(json.dumps(lbl_report), encoding="utf-8")
    monkeypatch.setenv("VAELOOM_NO_DOTENV", "1")
    monkeypatch.setenv("SECOND_JUDGE_API_KEY", "dummy-key")
    monkeypatch.setattr(ij.SecondJudge, "score", lambda self, c, t, cand, *, archetype=None: 10)
    monkeypatch.setattr(sys, "argv", [
        "layer3_interjudge.py",
        "--report", str(lbl_rpt_path),
        "--tasks", str(lbl_spec_path),
        "--json", str(lbl_out_path),
    ])
    assert ij.main() == 0
    lbl_out = json.loads(lbl_out_path.read_text(encoding="utf-8"))
    ci_keys = [k for k in lbl_out["per_criterion_mean_delta"] if k.endswith(":constraint_and_impact")]
    assert len(ci_keys) == 2
