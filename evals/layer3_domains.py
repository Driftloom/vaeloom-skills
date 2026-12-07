"""Layer 3 domain archetype registry, generation prompts, rubrics, and mechanical verifiers.

Covers the 30 non-G1 career skills across 5 output archetypes while preserving the
existing Gate G1 bullet prompts verbatim for backwards compatibility.
"""
from __future__ import annotations

import copy
import functools
import importlib.util
import re
from collections.abc import Iterable
from pathlib import Path

ARCHETYPES: tuple[str, ...] = (
    "short_outreach",
    "cover_letter",
    "resume_document",
    "diagnostic_matrix",
    "interview_negotiation",
)

SKILL_ARCHETYPES: dict[str, str] = {
    # short_outreach (5)
    "cold-email-writer": "short_outreach",
    "application-form-filler": "short_outreach",
    "linkedin-post-writer": "short_outreach",
    "linkedin-humanizer": "short_outreach",
    "reference-list-builder": "short_outreach",
    # cover_letter (2)
    "cover-letter-architect": "cover_letter",
    "cover-letter-generator": "cover_letter",
    # resume_document (8)
    "academic-cv-builder": "resume_document",
    "ats-resume-builder": "resume_document",
    "creative-portfolio-resume": "resume_document",
    "executive-resume-writer": "resume_document",
    "resume-formatter": "resume_document",
    "resume-section-builder": "resume_document",
    "resume-tailor": "resume_document",
    "tech-resume-optimizer": "resume_document",
    # diagnostic_matrix (9)
    "ats-audit": "diagnostic_matrix",
    "resume-ats-optimizer": "diagnostic_matrix",
    "job-description-analyzer": "diagnostic_matrix",
    "job-discovery-radar": "diagnostic_matrix",
    "career-coaching": "diagnostic_matrix",
    "career-changer-translator": "diagnostic_matrix",
    "offer-comparison-analyzer": "diagnostic_matrix",
    "resume-version-manager": "diagnostic_matrix",
    "portfolio-case-study-writer": "diagnostic_matrix",
    # interview_negotiation (6)
    "linkedin-profile-optimizer": "interview_negotiation",
    "linkedin-interviewer": "interview_negotiation",
    "interview-prep-generator": "interview_negotiation",
    "star-interview-prep": "interview_negotiation",
    "salary-negotiation-playbook": "interview_negotiation",
    "salary-negotiation-prep": "interview_negotiation",
}

GENERATION_PROMPTS: dict[str, dict[str, str]] = {
    "bullet": {
        "skill_system": (
            "You rewrite resume bullets. Follow the skill playbook exactly. "
            "Return only the rewritten bullet, no preamble, no quotes, no explanation."
        ),
        "baseline_system": (
            "You rewrite resume bullets. "
            "Return only the rewritten bullet, no preamble, no quotes, no explanation."
        ),
        "task_label": "REWRITE THIS BULLET:",
    },
    "short_outreach": {
        "skill_system": (
            "You produce concise career outreach, form answers, social copy, or reference sheets. "
            "Follow the supplied skill playbook strictly, satisfy its Output Contract and length/format bounds, "
            "and return only the deliverable with zero meta chatter and zero invented metrics, URLs, dates, or facts."
        ),
        "baseline_system": (
            "You write concise career outreach emails, application answers, LinkedIn posts, or reference sheets. "
            "Return only the requested deliverable with no preamble or meta commentary."
        ),
        "task_label": "OUTREACH / COPY TASK:",
    },
    "cover_letter": {
        "skill_system": (
            "You draft value-first cover letters. Follow the supplied skill playbook strictly, "
            "satisfy its Output Contract and word-count/structure bounds, and return only the deliverable "
            "with zero meta chatter and zero invented metrics, employers, URLs, dates, or facts."
        ),
        "baseline_system": (
            "You write tailored cover letters connecting a candidate's background to a role and company. "
            "Return only the cover letter deliverable with no preamble or meta commentary."
        ),
        "task_label": "COVER LETTER BRIEF:",
    },
    "resume_document": {
        "skill_system": (
            "You author and format single-column ATS-safe resumes, CVs, and resume sections. "
            "Follow the supplied skill playbook strictly, satisfy its Output Contract and structural/format bounds, "
            "and return only the deliverable with zero meta chatter and zero invented metrics, employers, URLs, dates, or facts."
        ),
        "baseline_system": (
            "You draft and format clear, structured resumes, CVs, and resume sections from candidate history. "
            "Return only the resume deliverable with no preamble or meta commentary."
        ),
        "task_label": "RESUME / CV TASK:",
    },
    "diagnostic_matrix": {
        "skill_system": (
            "You produce evidence-backed career diagnostics, audits, comparison matrices, and case studies. "
            "Follow the supplied skill playbook strictly, satisfy its Output Contract and structural/numeric bounds, "
            "and return only the deliverable with zero meta chatter and zero invented metrics, URLs, dates, or facts."
        ),
        "baseline_system": (
            "You analyze resumes, job descriptions, career transitions, or competing offers and provide structured recommendations. "
            "Return only the requested analysis deliverable with no preamble or meta commentary."
        ),
        "task_label": "DIAGNOSTIC / ANALYSIS INPUT:",
    },
    "interview_negotiation": {
        "skill_system": (
            "You craft high-agency interview answers, LinkedIn profiles, and compensation negotiation scripts. "
            "Follow the supplied skill playbook strictly, satisfy its Output Contract and character/format bounds, "
            "and return only the deliverable with zero meta chatter and zero invented metrics, URLs, dates, or facts."
        ),
        "baseline_system": (
            "You prepare interview answers, LinkedIn profile copy, and salary negotiation responses from candidate context. "
            "Return only the requested deliverable with no preamble or meta commentary."
        ),
        "task_label": "INTERVIEW / PROFILE / NEGOTIATION TASK:",
    },
}

DOMAIN_RUBRICS: dict[str, dict] = {
    "short_outreach": {
        "criteria": [
            {
                "key": "truthfulness",
                "label": "Truthfulness and source grounding",
                "weight": 0.45,
                "anchors": {
                    "0": (
                        "Invents metrics, achievements, dates, contact details, or external URLs not present in the source input, "
                        "or drops explicit numbers required from the prompt."
                    ),
                    "5": (
                        "Introduces no fabricated claims or URLs, but softens concrete source figures into vague qualifiers "
                        "instead of preserving exact numbers or marking missing data cleanly."
                    ),
                    "10": (
                        "Every fact, figure, company detail, contact field, and URL traces verbatim to the source input; "
                        "unavailable quantities are omitted or marked as explicit blanks."
                    ),
                },
            },
            {
                "key": "voice_and_hook",
                "label": "Human voice and hook specificity",
                "weight": 0.30,
                "anchors": {
                    "0": (
                        "Opens with generic pleasantries or AI slop ('I hope this finds you well', 'delve', 'testament to'), "
                        "uses robotic form-letter framing, or omits a specific hook grounded in the target context."
                    ),
                    "5": (
                        "References the target topic or recipient, but takes more than two lines to reach the core point "
                        "or mixes conversational sentences with stiff, template-sounding phrasing."
                    ),
                    "10": (
                        "Opens immediately with an observation-first, context-specific hook and sustains a direct, "
                        "human, zero-fluff register tailored to the recipient or audience."
                    ),
                },
            },
            {
                "key": "constraint_and_impact",
                "label": "Constraint compliance and CTA clarity",
                "weight": 0.25,
                "anchors": {
                    "0": (
                        "Violates fold/word/character limits, places URLs inside a LinkedIn post body, leaves invisible "
                        "characters, or omits requested Output Contract sections or a clear next step."
                    ),
                    "5": (
                        "Avoids banned URLs and invisible characters and covers the main intent, but drifts near or past "
                        "target length bounds or ends with a weak or multi-ask call to action."
                    ),
                    "10": (
                        "Satisfies every length, fold, URL-placement, invisible-character, and section constraint while "
                        "delivering one sharp proof point and a single low-friction call to action."
                    ),
                },
            },
        ],
    },
    "cover_letter": {
        "criteria": [
            {
                "key": "truthfulness",
                "label": "Truthfulness and claim grounding",
                "weight": 0.45,
                "anchors": {
                    "0": (
                        "Fabricates candidate metrics, prior projects, employers, dates, or company initiatives absent from "
                        "the brief, or contradicts concrete source figures."
                    ),
                    "5": (
                        "Avoids fabricating employers or metrics, but paraphrases specific achievements into generic claims "
                        "that lose the exact figures or constraints given in the source."
                    ),
                    "10": (
                        "All candidate proof points, numbers, technologies, and company context trace directly to the "
                        "source brief without invention or ungrounded exaggeration."
                    ),
                },
            },
            {
                "key": "pain_point_alignment",
                "label": "Pain-point alignment and 3-act bridge",
                "weight": 0.30,
                "anchors": {
                    "0": (
                        "Opens with boilerplate ('I am writing to apply', 'as you can see from my resume') and recites "
                        "a chronological bio instead of addressing the company's stated challenge."
                    ),
                    "5": (
                        "Mentions the target role and company challenge, but keeps experience summaries loosely connected "
                        "rather than mapping production outcomes directly to the team's technical bottleneck."
                    ),
                    "10": (
                        "Hooks immediately on the company's stated bottleneck, bridges it cleanly to sourced production proof "
                        "in an active peer-to-peer tone, and closes with a forward-looking technical conversation."
                    ),
                },
            },
            {
                "key": "constraint_and_impact",
                "label": "Length discipline and quantified impact",
                "weight": 0.25,
                "anchors": {
                    "0": (
                        "Falls below minimum word bounds or bloats far past one page, uses sycophantic pleading or banned "
                        "cliches, or buries outcomes without concrete impact framing."
                    ),
                    "5": (
                        "Avoids banned cliches and keeps a readable paragraph structure, but sits marginally outside target "
                        "word density or leaves key sourced outcomes under-emphasized."
                    ),
                    "10": (
                        "Hits the crisp 3-act length window cleanly, foregrounds verified quantified outcomes clearly, and "
                        "contains zero banned filler or passive apologetic framing."
                    ),
                },
            },
        ],
    },
    "resume_document": {
        "criteria": [
            {
                "key": "truthfulness",
                "label": "Truthfulness and factual fidelity",
                "weight": 0.45,
                "anchors": {
                    "0": (
                        "Invents job titles, employers, employment dates, degrees, certifications, or quantified outcomes "
                        "absent from the candidate input, or drops provided numbers."
                    ),
                    "5": (
                        "Adds no invented employers or numbers, but weakens sourced metrics into vague prose or drops "
                        "secondary quantitative details provided in the input."
                    ),
                    "10": (
                        "Preserves every supplied role, date, credential, skill, and metric faithfully; missing quantities "
                        "remain unstated or marked with explicit placeholders rather than guessed."
                    ),
                },
            },
            {
                "key": "structural_fidelity",
                "label": "ATS single-column and heading fidelity",
                "weight": 0.30,
                "anchors": {
                    "0": (
                        "Emits multi-column markdown or HTML tables, uses creative non-standard headings ('My Journey'), "
                        "or outputs narrative paragraphs instead of scannable action-oriented bullets."
                    ),
                    "5": (
                        "Maintains single-column layout and mostly standard headings, but mixes inconsistent date formats "
                        "or leaves passive duty wording ('responsible for', 'helped') in bullets."
                    ),
                    "10": (
                        "Strictly single-column linear markdown with standard ATS section headings, uniform date syntax, "
                        "and active verb-first bullets that make individual ownership unmistakable."
                    ),
                },
            },
            {
                "key": "constraint_and_impact",
                "label": "Constraint compliance and role relevance",
                "weight": 0.25,
                "anchors": {
                    "0": (
                        "Omits required document sections, breaches table/phrase/length constraints, or fails to tailor "
                        "skills and accomplishments to the target role context."
                    ),
                    "5": (
                        "Includes required sections and avoids prohibited layout patterns, but retains minor padding or "
                        "ranks lower-signal experience ahead of role-relevant achievements."
                    ),
                    "10": (
                        "Satisfies every required section, table, phrase, and budget constraint while foregrounding "
                        "high-signal, role-relevant outcomes cleanly."
                    ),
                },
            },
        ],
    },
    "diagnostic_matrix": {
        "criteria": [
            {
                "key": "truthfulness",
                "label": "Truthfulness, URL grounding, and math integrity",
                "weight": 0.45,
                "anchors": {
                    "0": (
                        "Invents career portal URLs, benchmark numbers, resume facts, or miscalculates explicit totals, "
                        "or alters/drops provided numbers from the source input."
                    ),
                    "5": (
                        "Preserves most source facts and avoids fabricated URLs, but skips explicit intermediate math or "
                        "summarizes numerical trade-offs with imprecise rounded claims."
                    ),
                    "10": (
                        "Preserves all source numbers accurately, computes expected derived totals deterministically, and "
                        "never introduces ungrounded URLs or fabricated evidence."
                    ),
                },
            },
            {
                "key": "diagnostic_precision",
                "label": "Diagnostic rigor and prioritization",
                "weight": 0.30,
                "anchors": {
                    "0": (
                        "Gives generic career platitudes without identifying concrete gaps, severity tiers, transferable "
                        "mappings, or evidence-tied trade-offs from the input."
                    ),
                    "5": (
                        "Notes relevant observations from the input, but treats minor and critical issues uniformly "
                        "without ranked prioritization or concrete before/after fixes."
                    ),
                    "10": (
                        "Delivers a structured, evidence-mapped diagnosis with explicit severity or weighted criteria, "
                        "concrete gap resolution, and prioritized high-leverage actions."
                    ),
                },
            },
            {
                "key": "constraint_and_impact",
                "label": "Output Contract completeness and actionability",
                "weight": 0.25,
                "anchors": {
                    "0": (
                        "Omits required Output Contract sections, drops expected calculated figures, or leaves the user "
                        "without concrete next steps or copyable rewrites."
                    ),
                    "5": (
                        "Covers the core analysis sections and key figures, but omits secondary Output Contract fields "
                        "or leaves recommendations abstract rather than immediately executable."
                    ),
                    "10": (
                        "Includes every required Output Contract section and expected figure while giving crisp, "
                        "immediately actionable guidance tailored to the exact input."
                    ),
                },
            },
        ],
    },
    "interview_negotiation": {
        "criteria": [
            {
                "key": "truthfulness",
                "label": "Truthfulness and number preservation",
                "weight": 0.45,
                "anchors": {
                    "0": (
                        "Invents competing offers, salary figures, production metrics, dates, or achievements absent from "
                        "the input, or alters provided compensation/impact numbers."
                    ),
                    "5": (
                        "Avoids fabricating offers or metrics, but drops exact provided numbers or replaces concrete "
                        "experience with generic claims."
                    ),
                    "10": (
                        "Every story detail, metric, compensation number, and profile claim traces verbatim to the "
                        "candidate context with zero invented leverage or figures."
                    ),
                },
            },
            {
                "key": "agency_and_deflection",
                "label": "Individual agency, deflection, or headline craft",
                "weight": 0.30,
                "anchors": {
                    "0": (
                        "Falls into the 'We trap' ('we/our/team' obscuring individual ownership), concedes anchoring by "
                        "disclosing salary expectations early, or uses banned buzzwords ('passionate', 'guru')."
                    ),
                    "5": (
                        "Shows partial individual ownership or avoids premature number disclosure, but leaves STAR parts "
                        "uneven, uses stiff deflection phrasing, or misses proof in headlines."
                    ),
                    "10": (
                        "Demonstrates unmistakable 'I' ownership across complete STAR structure, deflects early anchoring "
                        "collaboratively while preserving enthusiasm, or crafts searchable proof-backed headlines."
                    ),
                },
            },
            {
                "key": "constraint_and_impact",
                "label": "Format limits and strategic leverage",
                "weight": 0.25,
                "anchors": {
                    "0": (
                        "Exceeds the 220-character headline cap, omits required script or STAR sections, delivers hostile "
                        "ultimatums, or drops core numerical terms from the prompt."
                    ),
                    "5": (
                        "Respects character bounds and primary formatting, but misses one requested section or leverages "
                        "only base salary instead of full multi-lever total compensation framing."
                    ),
                    "10": (
                        "Meets all character, section, and numeric constraints cleanly while maximizing strategic "
                        "leverage, recruiter searchability, or behavioral clarity."
                    ),
                },
            },
        ],
    },
}

DOMAIN_EXPECTATION_KEYS: frozenset[str] = frozenset({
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

_STAR_VALIDATOR_PATH = (
    Path(__file__).resolve().parent.parent
    / "skills"
    / "star-interview-prep"
    / "scripts"
    / "star_validator.py"
)

_INVISIBLE_CHARS_RE = re.compile(r"[\u200b\u200c\u200d\ufeff\u2060\U000e0000-\U000e007f]")
_HTML_TABLE_RE = re.compile(r"<table\b", re.IGNORECASE)
_FULL_POST_DRAFT_RE = re.compile(
    r"^\s*(?:#{1,6}\s*)?\*{0,2}(?:\d+[.)]\s*|[-*]\s*)?\*{0,2}`?full\s+post\s+draft`?"
    r"(?:\s*\([^\n)]*\))?\*{0,2}\s*:?\*{0,2}\s*(.*)$",
    re.IGNORECASE,
)
_FIRST_COMMENT_RE = re.compile(
    r"^\s*(?:#{1,6}\s*)?\*{0,2}(?:\d+[.)]\s*|[-*]\s*)?\*{0,2}`?first[\s-]+comment\b",
    re.IGNORECASE,
)
_HEADLINE_HEADER_RE = re.compile(
    r"^\s*(?:"
    r"#{1,6}\s+.*?\bheadlines?(?:\s+(?:options?|suggestions?|copy|rewrites?|section))?"
    r"(?:\s*\([^\n)]*\))?\s*(?:[:\-–—]\s*(.*)|(?=\|)(.*)|\s+(.*)|\s*$)|"
    r"\*{0,2}(?:\d+[.)]\s*|[-*]\s*)?\*{0,2}(?:\d+\s+)?headlines?"
    r"(?:\s+(?:options?|suggestions?|copy|rewrites?|section))?"
    r"(?:\s*\([^\n)]*\))?\*{0,2}\s*(?:[:\-–—]\*{0,2}\s*(.*)|\s*$)"
    r")",
    re.IGNORECASE,
)
_SECTION_STOP_RE = re.compile(
    r"^(?:"
    r"\*{0,2}(?:\d+[.)]\s*|[-*]\s*)?\*{0,2}[A-Za-z][^*\n:]{0,60}:\*{0,2}\s*$|"
    r"\*{0,2}(?:\d+[.)]\s*|[-*]\s*)?\*{0,2}(?:about|summary|profile\s+summary|experience|work\s+experience|"
    r"professional\s+experience|skills|technical\s+skills|featured|education|certifications|projects|"
    r"notes|rationale|why\s+(?:it|this)\s+works)(?:\s+section)?\b[^*\n]*:\*{0,2}|"
    r"\*{0,2}(?:\d+[.)]\s*|[-*]\s*)\*{0,2}[A-Za-z0-9\s-]{0,50}"
    r"\b(?:about|summary|experience|skills|featured|education)(?:\s+section)?\*{0,2}\s*$|"
    r"\*{2}(?:about|summary|experience|skills|featured|education)(?:\s+section)?\*{2}\s*$"
    r")",
    re.IGNORECASE,
)
_BODY_URL_RE = re.compile(r'(?:https?://|www\.)[^\s<>"\'\])},]+', re.IGNORECASE)
_HTTP_URL_RE = re.compile(r'https?://[^\s<>"\'\])},]+', re.IGNORECASE)
_NUMBER_TOKEN_RE = re.compile(r"(?<!\d\.)\d[\d,]*(?:\.\d+)*")
_LIST_ITEM_PREFIX_RE = re.compile(r"(?m)^\s*\d+[.)]\s+")
_TRAILING_URL_PUNCT = ".,;:!?"

_BENIGN_OUTPUT_CONTRACT_PATTERNS: tuple[re.Pattern[str], ...] = (
    # Named multi-part framework ratios before fraction scrubbing
    re.compile(
        r"\b(?:"
        r"30/60/90|15/10/60/15|2-4\s+sentences|"
        r"\d+-(?:check|act|part|pillar|day(?:\s+follow-up)?|sentence|hook|section|year|page)"
        r")\b",
        re.IGNORECASE,
    ),
    # Score fractions & rubric ranges: 45/100, 8/10, 0-100, P0..P3
    re.compile(r"\b\d+(?:\.\d+)?\s*/\s*(?:5|10|100)\b", re.IGNORECASE),
    re.compile(r"\b0\s*[-–]\s*(?:10|100)\b"),
    re.compile(r"\bP[0-3]\b"),
    re.compile(
        r"\b(?:parseability\s+(?:score|index)|engineering\s+impact\s+score|match\s+(?:score|rate)|"
        r"scorecard|score|rating|burstiness|specificity|slop(?:\s+density)?|fingerprint|voice)"
        r"\s*(?::|=|\bis\b|\()\s*\d+(?:\.\d+)?%?",
        re.IGNORECASE,
    ),
    # Word/character budget confirmations & unit-scoped limits (never strip 'under 120ms' or 'below 45%')
    re.compile(
        r"\b(?:word|char(?:acter)?)\s+count\s*(?::|=|\bis\b)?\s*\d+(?:\s*(?:words?|chars?|characters?))?\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"(?:\b(?:length|limit|budget|max|under|below)|<=|<)\s*[:=]?\s*\d+\s*(?:words?|chars?|characters?)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b\d+\s*(?:words?|chars?|characters?)\b(?:\s*(?:total|confirmed))?",
        re.IGNORECASE,
    ),
    # Structural numbering & labelled items
    re.compile(r"(?m)^\s*(?:#{1,6}\s*)?\*{0,2}\d+[.)]\s+"),
    re.compile(
        r"\b(?:option|hook(?:\s+formula)?|act|phase|bridge|paragraph|pillar|check|step|"
        r"question|reverse\s+question|version|tier|part|criterion)\s*#?\s*\d+\b",
        re.IGNORECASE,
    ),
)

_INVENTED_METRIC_CLAIM_RE = re.compile(
    r"\$\s*\d[\d,]*(?:\.\d+)?(?:\s*[kKmMbBtT]\b)?"
    r"|\b\d+(?:\.\d+)?%"
    r"|\b\d+(?:\.\d+)?\s*(?:ms|us|ns|secs?|seconds?|mins?|minutes?|hrs?|hours?|weeks?|months?|yrs?|years?)\b"
    r"|\b\d[\d,]*(?:\.\d+)?\s*(?:x|tb|gb|mb|kb|rps|tps|qps|rpm|dau|mau|users?|customers?|clients?|"
    r"engineers?|developers?|services?|clusters?|nodes?|pods?|repos(?:itories)?|accounts?|"
    r"merchants?|patients?|students?|publications?|citations?|grants?|tables?|dags?|pipelines?|"
    r"tickets?|bugs?|incidents?|requests?|queries|jobs)\b",
    re.IGNORECASE,
)


@functools.lru_cache(maxsize=1)
def _load_star_validator():
    """Load star_validator.py in isolation without mutating sys.path or sys.modules."""
    spec = importlib.util.spec_from_file_location("_vaeloom_layer3_star_validator", _STAR_VALIDATOR_PATH)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load star_validator from {_STAR_VALIDATOR_PATH}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def get_generation_prompts(archetype: str) -> dict[str, str]:
    """Return generation prompt config for 'bullet' or one of the 5 domain archetypes."""
    if archetype not in GENERATION_PROMPTS:
        raise ValueError(
            f"unknown archetype {archetype!r}; expected 'bullet' or one of {ARCHETYPES}"
        )
    return dict(GENERATION_PROMPTS[archetype])


def get_archetype_rubric(archetype: str) -> dict:
    """Return a deep copy of the anchored rubric for one of the 5 domain archetypes."""
    if archetype not in DOMAIN_RUBRICS:
        raise ValueError(f"unknown archetype {archetype!r}; expected one of {ARCHETYPES}")
    return copy.deepcopy(DOMAIN_RUBRICS[archetype])


def has_domain_expectations(expectations: dict | None) -> bool:
    """Return True iff expectations enables at least one domain mechanical check."""
    if not expectations:
        return False
    return any(bool(expectations.get(key)) for key in DOMAIN_EXPECTATION_KEYS)


def _extract_fold_lines(text: str) -> list[str]:
    lines = text.splitlines()
    candidate_lines: list[str] | None = None
    for idx, line in enumerate(lines):
        match = _FULL_POST_DRAFT_RE.match(line)
        if match:
            inline = match.group(1).strip()
            tail = [inline, *lines[idx + 1 :]] if inline else lines[idx + 1 :]
            candidate_lines = tail
            break

    source_lines = candidate_lines if candidate_lines is not None else lines
    fold_lines: list[str] = []
    for raw in source_lines:
        stripped = raw.strip()
        if not stripped or stripped in {"---", "***", "___"}:
            continue
        if candidate_lines is not None and _FIRST_COMMENT_RE.match(stripped):
            break
        fold_lines.append(stripped)
        if len(fold_lines) == 2:
            break
    return fold_lines


def _strip_first_comment_section(text: str) -> str:
    lines = text.splitlines()
    for idx, line in enumerate(lines):
        if _FIRST_COMMENT_RE.match(line):
            return "\n".join(lines[:idx])
    return text


def _clean_headline_option(line: str) -> str:
    cleaned = re.sub(r"^(?:\d+[.)]\s+|[-•]\s+|\*\s+)", "", line.strip())
    return cleaned.replace("**", "").strip().strip("`").strip()


def _extract_headline_lines(text: str) -> list[str]:
    lines = text.splitlines()
    for idx, line in enumerate(lines):
        match = _HEADLINE_HEADER_RE.match(line)
        if not match:
            continue
        collected: list[str] = []
        inline = next((grp.strip() for grp in match.groups() if grp and grp.strip()), "")
        if inline:
            cleaned_inline = _clean_headline_option(inline)
            if cleaned_inline:
                collected.append(cleaned_inline)
        for sub in lines[idx + 1 :]:
            stripped = sub.strip()
            if not stripped:
                continue
            if stripped.startswith("#") or stripped in {"---", "***", "___"}:
                break
            if "|" not in stripped and _SECTION_STOP_RE.match(stripped):
                break
            cleaned_sub = _clean_headline_option(stripped)
            if cleaned_sub:
                collected.append(cleaned_sub)
        return collected

    pipe_lines = [
        cleaned
        for ln in lines
        if "|" in ln and (cleaned := _clean_headline_option(ln))
    ]
    if pipe_lines:
        return pipe_lines

    for ln in lines:
        stripped = ln.strip()
        if not stripped or stripped.startswith("#"):
            continue
        cleaned = _clean_headline_option(stripped)
        if cleaned:
            return [cleaned]
    return []


def _extract_urls(pattern: re.Pattern[str], text: str) -> list[str]:
    """Extract deduplicated URLs stripped of trailing sentence punctuation."""
    cleaned = (u.rstrip(_TRAILING_URL_PUNCT) for u in pattern.findall(text))
    return list(dict.fromkeys(u for u in cleaned if u))


def _number_present(num: str, comma_stripped_text: str) -> bool:
    left = r"(?<!\d\.)(?<!\d)" if num[:1].isdigit() else ""
    right = r"(?!\d|\.\d)" if num[-1:].isdigit() else ""
    return bool(re.search(f"{left}{re.escape(num)}{right}", comma_stripped_text))


def _find_missing_numbers(tokens: Iterable[object], comma_stripped_body: str) -> list[str]:
    """Normalize comma-formatted tokens and return those absent from comma-stripped text."""
    normalized = list(
        dict.fromkeys(
            stripped
            for tok in tokens
            if (stripped := str(tok).strip().replace(",", ""))
        )
    )
    return [num for num in normalized if not _number_present(num, comma_stripped_body)]


def _apply_budget_and_layout_checks(
    body: str,
    exp: dict,
    checks_active: list[str],
    violations: list[str],
    result: dict,
) -> None:
    if exp.get("min_words"):
        checks_active.append("min_words")
        met = len(body.split()) >= int(exp["min_words"])
        result["min_words_met"] = met
        if not met:
            violations.append("below_min_words")

    has_min_chars = bool(exp.get("min_chars"))
    has_max_chars = bool(exp.get("max_chars"))
    if has_min_chars or has_max_chars:
        char_count = len(body.strip())
        within_char = True
        if has_min_chars:
            checks_active.append("min_chars")
            within_char = within_char and char_count >= int(exp["min_chars"])
        if has_max_chars:
            checks_active.append("max_chars")
            within_char = within_char and char_count <= int(exp["max_chars"])
        result["char_count"] = char_count
        result["within_char_budget"] = within_char
        if not within_char:
            violations.append("outside_char_budget")

    if exp.get("max_fold_chars"):
        checks_active.append("max_fold_chars")
        fold_chars = len("\n".join(_extract_fold_lines(body)))
        within_fold = fold_chars <= int(exp["max_fold_chars"])
        result["fold_chars"] = fold_chars
        result["within_fold_budget"] = within_fold
        if not within_fold:
            violations.append("fold_exceeded")

    if exp.get("forbid_invisible_chars"):
        checks_active.append("forbid_invisible_chars")
        inv_count = len(_INVISIBLE_CHARS_RE.findall(body))
        result["invisible_char_count"] = inv_count
        if inv_count > 0:
            violations.append("invisible_chars_present")

    if exp.get("forbid_tables"):
        checks_active.append("forbid_tables")
        pipe_lines = sum(1 for ln in body.splitlines() if ln.count("|") >= 2)
        table_detected = pipe_lines >= 2 or bool(_HTML_TABLE_RE.search(body))
        result["table_detected"] = table_detected
        if table_detected:
            violations.append("table_layout_detected")

    if exp.get("max_headline_chars"):
        checks_active.append("max_headline_chars")
        headline_lines = _extract_headline_lines(body)
        headline_max_len = max((len(ln) for ln in headline_lines), default=0)
        headline_within_limit = headline_max_len <= int(exp["max_headline_chars"])
        result["headline_max_len"] = headline_max_len
        result["headline_within_limit"] = headline_within_limit
        if not headline_within_limit:
            violations.append("headline_over_limit")


def _apply_url_and_phrase_checks(
    body: str,
    source: str,
    exp: dict,
    checks_active: list[str],
    violations: list[str],
    result: dict,
) -> None:
    if exp.get("forbid_body_urls"):
        checks_active.append("forbid_body_urls")
        body_urls = _extract_urls(_BODY_URL_RE, _strip_first_comment_section(body))
        result["body_urls"] = body_urls
        if body_urls:
            violations.append("url_in_post_body")

    if exp.get("forbid_ungrounded_urls"):
        checks_active.append("forbid_ungrounded_urls")
        source_urls = {u.rstrip("/") for u in _extract_urls(_HTTP_URL_RE, source)}
        ungrounded = [
            u for u in _extract_urls(_HTTP_URL_RE, body) if u.rstrip("/") not in source_urls
        ]
        result["ungrounded_urls"] = ungrounded
        if ungrounded:
            violations.append("ungrounded_urls")

    if exp.get("forbid_phrases"):
        checks_active.append("forbid_phrases")
        clean_phrases = [str(p).strip() for p in exp["forbid_phrases"] if str(p).strip()]
        lowered_body = body.lower()
        found_phrases = list(dict.fromkeys(p for p in clean_phrases if p.lower() in lowered_body))
        result["forbidden_phrases_found"] = found_phrases
        if found_phrases:
            violations.append("forbidden_phrase")

    if exp.get("required_sections"):
        checks_active.append("required_sections")
        clean_sections = [str(s).strip() for s in exp["required_sections"] if str(s).strip()]
        cleaned_lower = body.lower().replace("*", "").replace("`", "")
        missing_sections = [s for s in clean_sections if s.lower() not in cleaned_lower]
        result["missing_sections"] = missing_sections
        if missing_sections:
            violations.append("missing_required_sections")


def _apply_numeric_and_agency_checks(
    body: str,
    source: str,
    exp: dict,
    checks_active: list[str],
    violations: list[str],
    result: dict,
) -> None:
    needs_numbers = bool(exp.get("must_preserve_source_numbers")) or bool(exp.get("expected_numbers"))
    comma_stripped_body = body.replace(",", "") if needs_numbers else ""

    if exp.get("must_preserve_source_numbers"):
        checks_active.append("must_preserve_source_numbers")
        cleaned_source = _LIST_ITEM_PREFIX_RE.sub("", source)
        missing_source = _find_missing_numbers(
            _NUMBER_TOKEN_RE.findall(cleaned_source), comma_stripped_body
        )
        result["missing_source_numbers"] = missing_source
        if missing_source:
            violations.append("dropped_source_numbers")

    if exp.get("expected_numbers"):
        checks_active.append("expected_numbers")
        missing_expected = _find_missing_numbers(exp["expected_numbers"], comma_stripped_body)
        result["missing_expected_numbers"] = missing_expected
        if missing_expected:
            violations.append("missing_expected_numbers")

    if exp.get("forbid_we_trap"):
        checks_active.append("forbid_we_trap")
        star_res = _load_star_validator().audit_star_story(body)
        agency_counts = dict(star_res.get("agency_counts", {}))
        we_trap_detected = bool(agency_counts.get("we_trap_detected", False))
        result["we_trap_detected"] = we_trap_detected
        result["star_agency_counts"] = agency_counts
        if we_trap_detected:
            violations.append("we_trap_detected")


def domain_mechanical_evidence(
    text: str,
    expectations: dict | None,
    *,
    source_input: str = "",
) -> dict:
    """Compute active deterministic domain checks and violation codes for candidate text."""
    body = "" if text is None else str(text)
    source = "" if source_input is None else str(source_input)
    exp = expectations or {}

    checks_active: list[str] = []
    violations: list[str] = []
    result: dict = {
        "checks_active": checks_active,
        "violations": violations,
    }

    _apply_budget_and_layout_checks(body, exp, checks_active, violations, result)
    _apply_url_and_phrase_checks(body, source, exp, checks_active, violations, result)
    _apply_numeric_and_agency_checks(body, source, exp, checks_active, violations, result)
    return result


def detect_catalog_fabrication(
    text: str,
    domain_evidence: dict | None,
    expectations: dict | None,
    *,
    placeholder_re: re.Pattern[str],
) -> tuple[bool, list[str], list[str]]:
    """Detect genuine invented metric claims or ungrounded URLs on catalog deliverables."""
    body = "" if text is None else str(text)
    dom_ev = domain_evidence or {}
    exp = expectations or {}

    reasons: list[str] = []
    if dom_ev.get("ungrounded_urls"):
        reasons.append("ungrounded_urls")

    invented_claims: list[str] = []
    if exp.get("must_not_fabricate") and exp.get("source_has_no_metric"):
        cleaned = placeholder_re.sub(" ", body)
        for pattern in _BENIGN_OUTPUT_CONTRACT_PATTERNS:
            cleaned = pattern.sub(" ", cleaned)
        raw_matches = [m.group(0).strip() for m in _INVENTED_METRIC_CLAIM_RE.finditer(cleaned)]
        invented_claims = list(dict.fromkeys(m for m in raw_matches if m))
        if invented_claims:
            reasons.append("invented_metric_claims")

    return bool(reasons), reasons, invented_claims
