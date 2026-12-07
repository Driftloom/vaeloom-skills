"""Tests for Layer 3 domain archetypes, rubrics, prompts, and mechanical verifiers."""
from __future__ import annotations

import importlib.util
import json
import sys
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
