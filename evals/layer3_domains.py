"""Layer 3 domain archetype registry, generation prompts, rubrics, and mechanical verifiers.

Covers the 30 non-G1 career skills across 5 output archetypes while preserving the
existing Gate G1 bullet prompts verbatim for backwards compatibility.
"""
from __future__ import annotations

import copy
import functools
import hashlib
import importlib.util
import json
import re
from collections.abc import Iterable
from pathlib import Path
from urllib.parse import urlsplit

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
    r"^\s*(?:"
    r"#{1,6}\s+(?:\d+[.)]\s*|[-*]\s*)?\*{0,2}`?first[\s-]+comment\b|"
    r"(?:\d+[.)]\s*|[-*]\s*)?\*{1,2}`?first[\s-]+comment\b[^\n:]{0,40}\*{0,2}\s*:?\s*$|"
    r"\*{0,2}(?:\d+[.)]\s*|[-*]\s*)?\*{0,2}`?first[\s-]+comment`?(?:\s*\([^\n)]*\))?\*{0,2}\s*:"
    r")",
    re.IGNORECASE,
)
_CLEANED_DRAFT_RE = re.compile(
    r"^\s*(?:#{1,6}\s*)?\*{0,2}(?:\d+[.)]\s*|[-*]\s*)?\*{0,2}`?cleaned\s+draft`?"
    r"(?:\s*\([^\n)]*\))?\*{0,2}\s*:?\*{0,2}\s*(.*)$",
    re.IGNORECASE,
)
_HEADLINE_HEADER_RE = re.compile(
    r"^\s*(?:"
    r"#{1,6}\s+.*?\bheadlines?(?:\s+(?:options?|suggestions?|copy|rewrites?|section))?"
    r"(?:\s*\([^\n)]*\))?\s*(?:[:\-\u2013\u2014]\s*(.*)|(?=\|)(.*)|\s+(.*)|\s*$)|"
    r"\*{0,2}(?:\d+[.)]\s*|[-*]\s*)?\*{0,2}(?:\d+\s+)?headlines?"
    r"(?:\s+(?:options?|suggestions?|copy|rewrites?|section))?"
    r"(?:\s*\([^\n)]*\))?\*{0,2}\s*(?:[:\-\u2013\u2014]\*{0,2}\s*(.*)|\s*$)"
    r")",
    re.IGNORECASE,
)
_SECTION_STOP_RE = re.compile(
    r"^(?:"
    r"\*{0,2}(?:\d+[.)]\s*|[-*]\s*)?\*{0,2}[A-Za-z][^*\n:]{0,60}:\*{0,2}\s*$|"
    r"\*{0,2}(?:\d+[.)]\s*|[-*]\s*)?\*{0,2}(?:about|summary|profile\s+summary|experience|work\s+experience|"
    r"professional\s+experience|skills|technical\s+skills|featured|education|certifications|projects|"
    r"notes|rationale|why\s+(?:it|this)\s+works|audit\s+report|5-check\s+score)(?:\s+section)?\b[^*\n]*:\*{0,2}|"
    r"\*{0,2}(?:\d+[.)]\s*|[-*]\s*)\*{0,2}[A-Za-z0-9\s-]{0,50}"
    r"\b(?:about|summary|experience|skills|featured|education)(?:\s+section)?\*{0,2}\s*$|"
    r"\*{2}(?:about|summary|experience|skills|featured|education)(?:\s+section)?\*{2}\s*$"
    r")",
    re.IGNORECASE,
)
_MD_TABLE_DIVIDER_RE = re.compile(
    r"^\s*(?:\|(?:\s*:?-{3,}:?\s*\|)+|\s*:?-{3,}:?\s*(?:\|\s*:?-{3,}:?\s*)+\|?)\s*$"
)
_BODY_URL_RE = re.compile(r'(?:https?://|www\.)[^\s<>"\'\])},]+', re.IGNORECASE)
_HTTP_URL_RE = re.compile(r'https?://[^\s<>"\'\])},]+', re.IGNORECASE)
_DATE_MM_YYYY_RE = re.compile(r"(?<![\d./])\b(0?[1-9]|1[0-2])/((?:19|20)\d{2})\b(?![\d/])")
_NUMBER_TOKEN_RE = re.compile(
    r"(?<![\d./])(?:0?[1-9]|1[0-2])/(?:19|20)\d{2}(?![\d/])|"
    r"(?:(?<![A-Za-z0-9.])[-+]\s*)?(?:\$\s*)?(?<!\d\.)\d[\d,]*(?:\.\d+)*"
    r"(?:\s*(?:%|(?:tb|gb|mb|kb|ms|us|ns|tps|qps|rps|rpm)\b|(?<=\d)x\b))?",
    re.IGNORECASE,
)
_QUANTITY_PARTS_RE = re.compile(
    r"^(?P<sign>[-+]?)(?P<currency>\$?)(?P<num>\d[\d.]*)(?P<unit>%|tb|gb|mb|kb|ms|us|ns|tps|qps|rps|rpm|x)?$",
    re.IGNORECASE,
)
_ALPHA_EXPLICIT_UNITS_ALTERNATION = r"ms|us|ns|kb|mb|gb|tb|tps|qps|rps|rpm|percent"
_MONTH_NAMES: dict[int, tuple[str, ...]] = {
    1: ("jan", "january"),
    2: ("feb", "february"),
    3: ("mar", "march"),
    4: ("apr", "april"),
    5: ("may",),
    6: ("jun", "june"),
    7: ("jul", "july"),
    8: ("aug", "august"),
    9: ("sep", "sept", "september"),
    10: ("oct", "october"),
    11: ("nov", "november"),
    12: ("dec", "december"),
}
_STAR_EXCLUDED_HEADING_RE = re.compile(
    r"\b(?:"
    r"questions?\s+to\s+ask|reverse\s+questions?|probing\s+questions?|follow[- ]?up\s+probes?|probes?|"
    r"red\s+flag(?:\s+answers?)?|company\s+research(?:\s+notes)?|tell\s+me\s+about\s+yourself|"
    r"role\s+analysis|predicted\s+questions|audit\s+report|coaching\s+notes?|"
    r"before\s*/\s*after|we[- ]trap\s+warnings?"
    r")\b",
    re.IGNORECASE,
)
_STAR_STORY_START_RE = re.compile(
    r"^\s*(?:#{1,6}\s*|(?:\d+[.)]\s*|[-*]\s*)?\*{0,2})(?:star\s+)?story\s*#?\s*\d+\b",
    re.IGNORECASE,
)
_LIST_ITEM_PREFIX_RE = re.compile(r"(?m)^\s*(?:\d+[.)]|[-*+])\s+")
_TRAILING_URL_PUNCT = ".,;:!?"

_BENIGN_OUTPUT_CONTRACT_PATTERNS: tuple[re.Pattern[str], ...] = (
    # Named multi-part framework ratios & recruiter skim/CTA timeframes before fraction scrubbing (keep '-year' unexempted)
    re.compile(
        r"\b(?:"
        r"30/60/90|15/10/60/15|2-4\s+sentences|"
        r"\d+-(?:check|act|part|pillar|day(?:\s+follow-up)?|sentence|hook|section|page)|"
        r"(?:5|10|15|20|30)-(?:second\s+(?:scan|skim|read)|minute\s+(?:chat|call|intro|sync|coffee))"
        r")\b",
        re.IGNORECASE,
    ),
    # Score fractions & rubric ranges: Parseability Score: 45/100, 8/10 rating, 0-100, P0..P3
    re.compile(
        r"(?:"
        r"\b(?:score(?:card)?|rating|rated|grade|index|out\s+of|rubric|anchor|total|parseability|match)\b"
        r"[^:\n=]{0,25}[:=\s(*]*\d+(?:\.\d+)?\s*/\s*(?:5|10|100)\b|"
        r"\b\d+(?:\.\d+)?\s*/\s*(?:5|10|100)\s*(?:pts?|points?|score|rating)\b"
        r")",
        re.IGNORECASE,
    ),
    re.compile(r"\b0\s*(?:-|\u2013)\s*(?:10|100)\b"),
    re.compile(r"\bP[0-3]\b"),
    re.compile(
        r"\b(?:parseability\s+(?:score|index)|engineering\s+impact\s+score|"
        r"(?:overall\s+|weighted\s+)?match\s+(?:score|rate)|"
        r"scorecard|score|rating|burstiness|specificity|slop(?:\s+density)?|fingerprint|voice|"
        r"(?:required|hard\s+requirements?|must[- ]have|preferred|nice[- ]to[- ]have|bonus(?:\s+skills?)?|core\s+match|fit)"
        r"(?:\s+(?:match|fit|score|skills?))?)"
        r"\s*(?::|=|\bis\b)\s*\*{0,2}\d+(?:\.\d+)?%?",
        re.IGNORECASE,
    ),
    # Word/character budget confirmations, workspace rate-limit policy caps & unit-scoped limits
    re.compile(
        r"(?:"
        r"\b(?:workspace\s+quotas?(?:\s*\([^)\n;$\d,%]*\))?|rate[- ]?limit(?:\s+(?:policy|cap|rule))?|quota(?:\s+cap)?)"
        r"(?:\s*(?::|=|\bis\b|\bat\b|\bof\b)\s*|\s*\(\s*|\s+)"
        r"(?:default\s*:\s*)?(?:max(?:imum)?(?:\s+(?:requests?|rate|limit|quota|cap))?\s*(?::|=|\bis\b|\bof\b)?\s*)?"
        r"\b\d+\s*requests?\s*/\s*(?:hr|hour|min|minute)(?:\s+(?:per\s+workspace|workspace\s+cap|cap))?\b"
        r"|"
        r"\b(?:default\s*:?\s*)?max(?:imum)?(?:\s+(?:requests?|rate|limit|quota|cap))?\s*(?::|=|\bis\b|\bof\b)?\s*"
        r"\b\d+\s*requests?\s*/\s*(?:hr|hour|min|minute)(?:\s+per\s+workspace)?\b"
        r"|"
        r"\b\d+\s*requests?\s*/\s*(?:hr|hour|min|minute)\s+(?:per\s+workspace|workspace\s+cap|cap)\b"
        r")",
        re.IGNORECASE,
    ),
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
    r"|\b\d+(?:\.\d+)?[\s-]*(?:ms|us|ns|secs?|seconds?|mins?|minutes?|hrs?|hours?|weeks?|months?|yrs?|years?)\b"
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


def _extract_heading_section(text: str, start_re: re.Pattern[str], stop_re: re.Pattern[str] | None) -> str | None:
    """Return section text starting at start_re until stop_re or peer/higher markdown heading."""
    lines = text.splitlines()
    for idx, line in enumerate(lines):
        match = start_re.match(line)
        if not match:
            continue
        parent_m = re.match(r"^\s*(#{1,6})\s+", line)
        parent_level = len(parent_m.group(1)) if parent_m else 0
        collected: list[str] = []
        inline = match.group(1).strip() if match.lastindex else ""
        if inline:
            collected.append(inline)
        for sub in lines[idx + 1 :]:
            stripped = sub.strip()
            if stop_re is not None and stop_re.match(sub):
                break
            sub_m = re.match(r"^\s*(#{1,6})\s+(.+)$", sub)
            if sub_m:
                sub_level = len(sub_m.group(1))
                if parent_level == 0 or sub_level <= parent_level:
                    break
            elif stripped in {"---", "***", "___"} and collected:
                # Only treat horizontal divider as section end for non-post sections when stop_re is set.
                pass
            collected.append(sub)
        return "\n".join(collected)
    return None


def _extract_full_post_draft(text: str) -> str | None:
    """Extract only the Full Post Draft section when headed, stopping at First Comment or peer heading."""
    lines = text.splitlines()
    for idx, line in enumerate(lines):
        match = _FULL_POST_DRAFT_RE.match(line)
        if not match:
            continue
        parent_m = re.match(r"^\s*(#{1,6})\s+", line)
        parent_level = len(parent_m.group(1)) if parent_m else 0
        collected: list[str] = []
        inline = match.group(1).strip()
        if inline:
            collected.append(inline)
        for sub in lines[idx + 1 :]:
            if _FIRST_COMMENT_RE.match(sub):
                break
            sub_m = re.match(r"^\s*(#{1,6})\s+(.+)$", sub)
            if sub_m:
                sub_level = len(sub_m.group(1))
                if parent_level == 0 or sub_level <= parent_level:
                    break
            elif "|" not in sub and _SECTION_STOP_RE.match(sub.strip()) and not _FULL_POST_DRAFT_RE.match(sub):
                if re.match(r"^\s*(?:\*{0,2}(?:\d+[.)]\s*|[-*]\s*)?\*{0,2}(?:why\s+(?:it|this)\s+works|rationale|notes|hook\s+(?:formula|rationale)|audit\s+report|5-check\s+score)\b)", sub, re.I):
                    break
            collected.append(sub)
        return "\n".join(collected)
    return None


def _extract_cleaned_draft(text: str) -> str | None:
    """Extract Cleaned Draft section before Audit Report / 5-Check Score / peer sections."""
    stop_re = re.compile(
        r"^\s*(?:#{1,6}\s*|(?:\d+[.)]\s*|[-*]\s*)?\*{0,2}`?)(?:audit\s+report|5-check\s+score|changes?\s+made)\b",
        re.IGNORECASE,
    )
    return _extract_heading_section(text, _CLEANED_DRAFT_RE, stop_re)


def _extract_fold_lines(text: str) -> list[str]:
    draft = _extract_full_post_draft(text)
    source_lines = draft.splitlines() if draft is not None else text.splitlines()
    fold_lines: list[str] = []
    for raw in source_lines:
        stripped = raw.strip()
        if not stripped or stripped in {"---", "***", "___"}:
            continue
        if draft is None and _FIRST_COMMENT_RE.match(stripped):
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
        parent_m = re.match(r"^\s*(#{1,6})\s+", line)
        parent_level = len(parent_m.group(1)) if parent_m else 0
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
            if stripped in {"---", "***", "___"}:
                break
            sub_m = re.match(r"^(#{1,6})\s+(.+)$", stripped)
            if sub_m:
                sub_level = len(sub_m.group(1))
                sub_title = sub_m.group(2).strip()
                if parent_level > 0 and sub_level <= parent_level:
                    break
                opt_m = re.match(
                    r"^(?:option|variant|version|choice|draft)\b[^:]*?(?::\s*(.*))?$",
                    sub_title,
                    re.IGNORECASE,
                )
                if opt_m:
                    opt_inline = (opt_m.group(1) or "").strip()
                    if opt_inline:
                        cleaned_opt = _clean_headline_option(opt_inline)
                        if cleaned_opt:
                            collected.append(cleaned_opt)
                    continue
                if _SECTION_STOP_RE.match(sub_title):
                    break
                break
            if "|" not in stripped and _SECTION_STOP_RE.match(stripped):
                # Allow standalone option-label lines like '**Option 1:**' or 'Option 1: <headline>'
                pure_opt = re.match(
                    r"^\*{0,2}(?:\d+[.)]\s*|[-*]\s*)?\*{0,2}(?:option|variant|version|choice|draft)\b\s*#?\s*\d*\*{0,2}\s*:\*{0,2}\s*(.*)$",
                    stripped,
                    re.IGNORECASE,
                )
                if pure_opt:
                    opt_inline = pure_opt.group(1).strip()
                    if opt_inline:
                        cleaned_opt = _clean_headline_option(opt_inline)
                        if cleaned_opt:
                            collected.append(cleaned_opt)
                    continue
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


def _canonicalize_url_for_compare(url: str) -> str:
    """Normalize scheme and host casing while keeping path, query, and fragment case intact."""
    cleaned = url.rstrip(_TRAILING_URL_PUNCT).rstrip("/")
    lowered = cleaned.lower()
    if lowered.startswith(("http://", "https://")):
        try:
            parts = urlsplit(cleaned)
        except ValueError:
            return cleaned
        path = parts.path.rstrip("/") if not (parts.query or parts.fragment) else parts.path
        out = f"{parts.scheme.lower()}://{parts.netloc.lower()}{path}"
        if parts.query:
            out += f"?{parts.query}"
        if parts.fragment:
            out += f"#{parts.fragment}"
        return out
    if lowered.startswith("www."):
        try:
            parts = urlsplit(f"http://{cleaned}")
        except ValueError:
            return cleaned
        path = parts.path.rstrip("/") if not (parts.query or parts.fragment) else parts.path
        out = f"{parts.netloc.lower()}{path}"
        if parts.query:
            out += f"?{parts.query}"
        if parts.fragment:
            out += f"#{parts.fragment}"
        return out
    return cleaned


def _normalize_quantity_token(raw: str) -> str:
    compact = re.sub(r"\s+", "", str(raw).strip().replace(",", ""))
    date_m = _DATE_MM_YYYY_RE.fullmatch(compact)
    if date_m:
        return f"{int(date_m.group(1)):02d}/{date_m.group(2)}"
    parts_m = _QUANTITY_PARTS_RE.fullmatch(compact)
    if parts_m:
        sign = parts_m.group("sign")
        currency = parts_m.group("currency")
        num = parts_m.group("num")
        unit = (parts_m.group("unit") or "").lower()
        return f"{sign}{currency}{num}{unit}"
    return compact


def _number_present(num: str, comma_stripped_text: str) -> bool:
    date_m = _DATE_MM_YYYY_RE.fullmatch(num)
    if date_m:
        month = int(date_m.group(1))
        year = date_m.group(2)
        names = "|".join(re.escape(name) for name in _MONTH_NAMES[month])
        date_pat = (
            rf"(?<![\d./])(?:0?{month}/{year}|{year}-0?{month})(?![\d/])"
            rf"|\b(?:{names})\.?\s+{year}\b"
        )
        return bool(re.search(date_pat, comma_stripped_text, re.IGNORECASE))

    parts_m = _QUANTITY_PARTS_RE.fullmatch(num)
    if parts_m:
        sign = parts_m.group("sign")
        currency = parts_m.group("currency")
        core = parts_m.group("num")
        unit = parts_m.group("unit") or ""

        if sign or currency:
            left = r"(?<![A-Za-z0-9.])"
        elif core[:1].isdigit():
            left = r"(?<!\d\.)(?<!\d)"
        else:
            left = ""

        sign_pat = rf"{re.escape(sign)}\s*" if sign else ""
        curr_pat = rf"{re.escape(currency)}\s*" if currency else ""
        core_pat = re.escape(core)

        if unit == "%":
            unit_pat = r"\s*(?:%|\bpercent\b)"
            right = ""
        elif unit:
            unit_pat = rf"\s*{re.escape(unit)}\b"
            right = ""
        else:
            unit_pat = ""
            right = rf"(?!\d|\.\d)(?!\s*(?:%|(?:{_ALPHA_EXPLICIT_UNITS_ALTERNATION})\b))"

        pat = f"{left}{sign_pat}{curr_pat}{core_pat}{right}{unit_pat}"
        for match in re.finditer(pat, comma_stripped_text, re.IGNORECASE):
            if not sign and (unit or currency):
                start = match.start()
                if start > 0 and comma_stripped_text[start - 1] == "-":
                    # Reject unary negative quantity (e.g. '-72%'), allow range ('50%-72%', '10-20ms').
                    prev_ch = comma_stripped_text[start - 2] if start >= 2 else ""
                    if not (prev_ch.isdigit() or prev_ch == "%"):
                        continue
            return True
        return False

    left = r"(?<!\d\.)(?<!\d)" if num[:1].isdigit() else ""
    right = r"(?!\d|\.\d)" if num[-1:].isdigit() else ""
    return bool(re.search(f"{left}{re.escape(num)}{right}", comma_stripped_text))


def _find_missing_numbers(tokens: Iterable[object], comma_stripped_body: str) -> list[str]:
    """Normalize comma-formatted quantity tokens and return those absent from comma-stripped text."""
    normalized = list(
        dict.fromkeys(
            norm
            for tok in tokens
            if (norm := _normalize_quantity_token(str(tok)))
        )
    )
    return [num for num in normalized if not _number_present(num, comma_stripped_body)]


def _parse_markdown_tables(lines: list[str]) -> list[tuple[list[str], list[list[str]]]]:
    """Return parsed GFM Markdown tables as (header_cells, data_rows)."""
    tables: list[tuple[list[str], list[list[str]]]] = []
    idx = 0
    n = len(lines)
    while idx + 1 < n:
        if "|" in lines[idx] and _MD_TABLE_DIVIDER_RE.match(lines[idx + 1]):
            header = [c.strip() for c in lines[idx].strip().strip("|").split("|")]
            idx += 2
            rows: list[list[str]] = []
            while idx < n and "|" in lines[idx] and lines[idx].strip():
                rows.append([c.strip() for c in lines[idx].strip().strip("|").split("|")])
                idx += 1
            tables.append((header, rows))
            continue
        idx += 1
    return tables


def _extract_heading_and_label_lines(body: str) -> list[str]:
    """Return section titles, bold/colon labels, and Markdown table column headers (excluding body prose)."""
    lines = body.splitlines()
    labels: list[str] = []
    for header, _ in _parse_markdown_tables(lines):
        for cell in header:
            cleaned_cell = cell.replace("*", "").replace("`", "").strip()
            if cleaned_cell:
                labels.append(cleaned_cell)

    for idx, raw in enumerate(lines):
        stripped = raw.strip()
        if not stripped:
            continue
        atx = re.match(r"^#{1,6}\s+(.+)$", stripped)
        if atx:
            cleaned = atx.group(1).replace("*", "").replace("`", "").strip(" #:")
            if cleaned:
                labels.append(cleaned)
            continue
        if idx + 1 < len(lines) and re.match(r"^(?:={3,}|-{3,})\s*$", lines[idx + 1].strip()):
            cleaned = stripped.replace("*", "").replace("`", "").strip(" :")
            if cleaned:
                labels.append(cleaned)
            continue
        bold_m = re.match(
            r"^(?:\d+[.)]\s+|[-*\u2022]\s+)?\*{1,2}([^*\n]{1,80}?)\*{1,2}\s*(?:[:\-\u2013\u2014]|$)",
            stripped,
        )
        if bold_m:
            cleaned = bold_m.group(1).replace("`", "").strip(" :")
            if cleaned:
                labels.append(cleaned)
        colon_m = re.match(r"^(?:\d+[.)]\s+|[-*\u2022]\s+)?([^*:\n]{1,70}):(?:\s|$)", stripped)
        if colon_m:
            cleaned = colon_m.group(1).replace("*", "").replace("`", "").strip()
            if cleaned:
                labels.append(cleaned)
            continue
        if (
            not re.match(r"^[-*\u2022]\s+", stripped)
            and "|" not in stripped
            and not stripped.endswith(".")
            and ", " not in stripped
            and len(stripped.split()) <= 7
            and len(stripped) <= 75
        ):
            cleaned = re.sub(r"^\d+[.)]\s+", "", stripped).replace("*", "").replace("`", "").strip()
            if cleaned:
                labels.append(cleaned)
    return labels


def _period_pattern(period_label: str) -> re.Pattern[str]:
    low = period_label.lower()
    if "year-1" in low or "year 1" in low or low == "y1":
        return re.compile(r"\byear[\s-]*1\b|\byr[\s-]*1\b|\by1\b|\bfirst[\s-]+year\b|\b1st[\s-]+year\b", re.I)
    if "steady" in low or "year 2" in low or "y2" in low:
        return re.compile(r"\bsteady[\s-]*state\b|\byear(?:s)?[\s-]*2\+?\b|\by2\+?\b|\bongoing\b", re.I)
    return re.compile(re.escape(period_label.strip()), re.I)


_TARGET_OFFER_SCOPE_RE = re.compile(
    r"(?:"
    r"^\s*(?:#{1,6}\s*|[-*+]\s*)?\*{0,2}target(?:\s*\*{1,2})?(?:\s*\([^)\n]*\))?\s*(?:$|:)"
    r"|^\s*(?:#{1,6}\s*|[-*+]\s*)?\*{0,2}counter(?:\s+offer)?(?:\s*\*{1,2})?(?:\s*\([^)\n]*\))?\s*(?:$|:)"
    r"|\btarget\s+(?:offer|ask|package|tc|comp(?:ensation)?|counter(?:[-\s]+offer)?|scenario|year[\s-]*1|steady[\s-]*state)\b"
    r"|\btarget\s*(?:[:=]|[-\u2013\u2014]\s+)|\(\s*target\s*\)|\bcounter[-\s]+offer\b"
    r")",
    re.IGNORECASE,
)
_CURRENT_OFFER_SCOPE_RE = re.compile(
    r"(?:"
    r"^\s*(?:#{1,6}\s*|[-*+]\s*)?\*{0,2}current(?:\s*\*{1,2})?(?:\s*\([^)\n]*\))?\s*(?:$|:)"
    r"|\b(?:written|current)\s+offer\b"
    r"|\bcurrent\s+(?:ask|package|tc|comp(?:ensation)?|scenario|year[\s-]*1|steady[\s-]*state)\b"
    r"|\bcurrent\s*(?:[:=]|[-\u2013\u2014]\s+)|\(\s*current\s*\)"
    r")",
    re.IGNORECASE,
)


def _offer_pattern(offer_label: str) -> re.Pattern[str]:
    cleaned = offer_label.strip()
    low = cleaned.lower()
    if low in {"current", "current offer"}:
        return re.compile(r"\b(?:current(?:\s+offer)?|written\s+offer)\b", re.I)
    if low in {"target", "target offer"}:
        return _TARGET_OFFER_SCOPE_RE
    short = re.sub(r"^offer\s+", "", cleaned, flags=re.IGNORECASE).strip()
    if short and short.lower() != low:
        return re.compile(rf"\b(?:offer\s+)?{re.escape(short)}\b", re.I)
    return re.compile(rf"\b{re.escape(cleaned)}\b", re.I)


def _expected_entry_present(spec_item: object, body: str) -> bool:
    raw = str(spec_item).strip()
    labeled_m = re.match(r"^(?:(?P<offer>[^|=]+?)\s*\|\s*)?(?P<period>[^=]+?)\s*=\s*(?P<value>.+)$", raw)
    if not labeled_m:
        norm = _normalize_quantity_token(raw)
        return bool(norm) and _number_present(norm, body.replace(",", ""))

    offer = labeled_m.group("offer").strip() if labeled_m.group("offer") else None
    period = labeled_m.group("period").strip()
    amount = _normalize_quantity_token(labeled_m.group("value").strip())
    offer_re = _offer_pattern(offer) if offer else None
    period_re = _period_pattern(period)
    other_offer_re = None
    if offer:
        canonical_offer = re.sub(r"^offer\s+", "", offer, flags=re.I).strip().lower()
        if canonical_offer in {"current", "current offer"}:
            other_offer_re = _TARGET_OFFER_SCOPE_RE
        elif canonical_offer in {"target", "target offer"}:
            other_offer_re = _CURRENT_OFFER_SCOPE_RE
        else:
            siblings = {
                "north": r"\b(?:offer\s+)?south\b",
                "south": r"\b(?:offer\s+)?north\b",
                "alpha": r"\b(?:offer\s+)?beta\b",
                "beta": r"\b(?:offer\s+)?alpha\b",
            }
            sib = siblings.get(canonical_offer)
            if sib:
                other_offer_re = re.compile(sib, re.I)

    lines = body.splitlines()
    for header, rows in _parse_markdown_tables(lines):
        # Table orientation A: offers are rows, periods are columns.
        period_cols = [c_idx for c_idx, h in enumerate(header) if period_re.search(h)]
        for row in rows:
            row_joined = " ".join(row)
            row_matches_offer = offer_re is None or bool(
                offer_re.search(row_joined) or any(offer_re.search(cell.strip()) for cell in row)
            )
            if row_matches_offer and period_cols:
                for c_idx in period_cols:
                    if c_idx < len(row) and _number_present(amount, row[c_idx].replace(",", "")):
                        return True
        # Table orientation B: periods are rows, offers are columns.
        if offer_re is not None:
            offer_cols = [c_idx for c_idx, h in enumerate(header) if offer_re.search(h)]
            for row in rows:
                row_label = row[0] if row else ""
                if period_re.search(row_label):
                    for c_idx in offer_cols:
                        if c_idx < len(row) and _number_present(amount, row[c_idx].replace(",", "")):
                            return True
        elif period_cols:
            for row in rows:
                for c_idx in period_cols:
                    if c_idx < len(row) and _number_present(amount, row[c_idx].replace(",", "")):
                        return True
        else:
            # Table with Offer rows or Period rows without matching columns (e.g. Metric | Amount)
            for row in rows:
                row_label = row[0] if row else ""
                if period_re.search(row_label) and _number_present(amount, " ".join(row).replace(",", "")):
                    return True

    # Prose / bulleted sections tracking active offer heading
    active_offer = False if offer_re is not None else True
    for idx, ln in enumerate(lines):
        stripped = ln.strip()
        if not stripped:
            continue
        has_target_offer = offer_re is not None and bool(offer_re.search(stripped))
        has_other_offer = other_offer_re is not None and bool(other_offer_re.search(stripped))
        if has_target_offer and not has_other_offer:
            active_offer = True
        elif has_other_offer and not has_target_offer:
            active_offer = False

        if not active_offer and not has_target_offer:
            continue

        clauses = [c.strip() for c in re.split(r"[;|]", stripped) if c.strip()]
        for clause in clauses:
            clause_has_other = other_offer_re is not None and bool(other_offer_re.search(clause))
            if offer_re is not None and clause_has_other and not offer_re.search(clause):
                continue
            if period_re.search(clause):
                if _number_present(amount, clause.replace(",", "")):
                    return True
                # Handle label on one line followed by indented amount on the next line.
                if idx + 1 < len(lines) and not _period_pattern(
                    "steady-state" if "year" in period.lower() else "year-1"
                ).search(lines[idx + 1]):
                    if _number_present(amount, lines[idx + 1].replace(",", "")):
                        return True
    return False


def _extract_star_stories(body: str) -> list[str]:
    """Isolate individual STAR story blocks while excluding reverse/probing questions and side notes."""
    lines = body.splitlines()
    kept_lines: list[str] = []
    skip_level: int | None = None
    skip_non_hash = False
    for ln in lines:
        stripped = ln.strip()
        hm = re.match(r"^(#{1,6})\s+(.+)$", stripped)
        if _STAR_STORY_START_RE.match(stripped):
            skip_level = None
            skip_non_hash = False
            kept_lines.append(ln)
            continue
        if hm:
            lvl = len(hm.group(1))
            title = hm.group(2).strip()
            if _STAR_EXCLUDED_HEADING_RE.search(title):
                skip_level = lvl
                skip_non_hash = False
                continue
            if skip_level is not None and lvl <= skip_level:
                skip_level = None
            skip_non_hash = False
        else:
            non_hash_head = re.match(
                r"^(?:\*{1,2}[^*\n]{1,70}\*{1,2}|[^:\n]{1,70}:)\s*$",
                stripped,
            )
            if non_hash_head and skip_level is None:
                if _STAR_EXCLUDED_HEADING_RE.search(stripped):
                    skip_non_hash = True
                    continue
                if skip_non_hash:
                    skip_non_hash = False
        if skip_level is not None or skip_non_hash:
            continue
        kept_lines.append(ln)

    cleaned_body = "\n".join(kept_lines).strip()
    if not cleaned_body:
        return [body]

    stories: list[list[str]] = []
    current: list[str] = []
    for ln in cleaned_body.splitlines():
        if _STAR_STORY_START_RE.match(ln):
            if current and any(x.strip() for x in current):
                stories.append(current)
            current = [ln]
        else:
            current.append(ln)
    if current and any(x.strip() for x in current):
        stories.append(current)

    story_texts = ["\n".join(blk).strip() for blk in stories if "\n".join(blk).strip()]
    return story_texts or [cleaned_body]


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
        post_draft = _extract_full_post_draft(body) if has_min_chars else None
        full_count = len(body.strip())
        min_scope_count = len(post_draft.strip()) if post_draft is not None else full_count
        within_char = True
        if has_min_chars:
            checks_active.append("min_chars")
            within_char = within_char and min_scope_count >= int(exp["min_chars"])
        if has_max_chars:
            checks_active.append("max_chars")
            within_char = within_char and full_count <= int(exp["max_chars"])
        result["char_count"] = min_scope_count if (has_min_chars and not has_max_chars) else full_count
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
        lines = body.splitlines()
        has_md_table = any(
            idx > 0 and "|" in lines[idx - 1] and bool(_MD_TABLE_DIVIDER_RE.match(lines[idx]))
            for idx in range(len(lines))
        )
        table_detected = has_md_table or bool(_HTML_TABLE_RE.search(body))
        result["table_detected"] = table_detected
        if table_detected:
            violations.append("table_layout_detected")

    if exp.get("max_headline_chars"):
        checks_active.append("max_headline_chars")
        headline_lines = _extract_headline_lines(body)
        result["headline_options_found"] = len(headline_lines)
        if not headline_lines:
            result["headline_max_len"] = 0
            result["headline_within_limit"] = False
            violations.append("headline_options_missing")
        else:
            headline_max_len = max(len(ln) for ln in headline_lines)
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
        post_draft = _extract_full_post_draft(body)
        url_scope = post_draft if post_draft is not None else _strip_first_comment_section(body)
        body_urls = _extract_urls(_BODY_URL_RE, url_scope)
        result["body_urls"] = body_urls
        if body_urls:
            violations.append("url_in_post_body")

    if exp.get("forbid_ungrounded_urls"):
        checks_active.append("forbid_ungrounded_urls")
        source_urls = {_canonicalize_url_for_compare(u) for u in _extract_urls(_BODY_URL_RE, source)}
        ungrounded = [
            u
            for u in _extract_urls(_BODY_URL_RE, body)
            if _canonicalize_url_for_compare(u) not in source_urls
        ]
        result["ungrounded_urls"] = ungrounded
        if ungrounded:
            violations.append("ungrounded_urls")

    if exp.get("forbid_phrases"):
        checks_active.append("forbid_phrases")
        clean_phrases = [str(p).strip() for p in exp["forbid_phrases"] if str(p).strip()]
        req_lower = {str(s).strip().lower() for s in exp.get("required_sections", [])}
        cleaned_draft = _extract_cleaned_draft(body) if ("cleaned draft" in req_lower or "audit report" in req_lower) else None
        phrase_scope = cleaned_draft if cleaned_draft is not None else body
        lowered_scope = phrase_scope.lower()
        found_phrases = list(dict.fromkeys(p for p in clean_phrases if p.lower() in lowered_scope))
        result["forbidden_phrases_found"] = found_phrases
        if found_phrases:
            violations.append("forbidden_phrase")

    if exp.get("required_sections"):
        checks_active.append("required_sections")
        clean_sections = [str(s).strip() for s in exp["required_sections"] if str(s).strip()]
        heading_labels = _extract_heading_and_label_lines(body)
        lowered_labels = [lbl.lower() for lbl in heading_labels]
        sec_lows = {s.lower() for s in clean_sections}
        is_star_task = bool(exp.get("forbid_we_trap")) or {"situation", "task", "action", "result"}.issubset(sec_lows)
        star_aliases = {"s": "situation", "t": "task", "a": "action", "r": "result"}
        if is_star_task:
            expanded = list(lowered_labels)
            for lbl in lowered_labels:
                if lbl in star_aliases:
                    expanded.append(star_aliases[lbl])
            lowered_labels = expanded
        missing_sections = []
        for sec in clean_sections:
            sec_low = sec.lower()
            sec_re = re.compile(rf"\b{re.escape(sec_low)}\b") if " " not in sec_low else None
            matched = any(
                (sec_low in lbl if sec_re is None else bool(sec_re.search(lbl)))
                for lbl in lowered_labels
            )
            if not matched:
                missing_sections.append(sec)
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
    comma_stripped_body = body.replace(",", "") if exp.get("must_preserve_source_numbers") else ""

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
        missing_expected = []
        for item in exp["expected_numbers"]:
            raw_item = str(item).strip()
            if not raw_item:
                continue
            if not _expected_entry_present(item, body):
                label = raw_item if "=" in raw_item else _normalize_quantity_token(raw_item)
                if label and label not in missing_expected:
                    missing_expected.append(label)
        result["missing_expected_numbers"] = missing_expected
        if missing_expected:
            violations.append("missing_expected_numbers")

    if exp.get("forbid_we_trap"):
        checks_active.append("forbid_we_trap")
        validator = _load_star_validator()
        stories = _extract_star_stories(body)
        audits = [dict(validator.audit_star_story(story).get("agency_counts", {})) for story in stories]
        trapped = [a for a in audits if bool(a.get("we_trap_detected", False))]
        we_trap_detected = bool(trapped)
        chosen = (
            max(trapped, key=lambda a: int(a.get("first_person_plural_we", 0)))
            if trapped
            else (
                max(audits, key=lambda a: int(a.get("first_person_singular_i", 0)))
                if audits
                else {}
            )
        )
        result["we_trap_detected"] = we_trap_detected
        result["star_agency_counts"] = chosen
        result["star_stories_audited"] = len(stories)
        if we_trap_detected:
            violations.append("we_trap_detected")


def domain_contract_fingerprint() -> str:
    """Hash domain verifier source, regex patterns/flags, and STAR validator dependencies."""
    mod_src = Path(__file__).read_text(encoding="utf-8")
    star_src = _STAR_VALIDATOR_PATH.read_text(encoding="utf-8") if _STAR_VALIDATOR_PATH.is_file() else ""
    deps = {
        "patterns": {
            "first_comment": [_FIRST_COMMENT_RE.pattern, _FIRST_COMMENT_RE.flags],
            "cleaned_draft": [_CLEANED_DRAFT_RE.pattern, _CLEANED_DRAFT_RE.flags],
            "headline_header": [_HEADLINE_HEADER_RE.pattern, _HEADLINE_HEADER_RE.flags],
            "section_stop": [_SECTION_STOP_RE.pattern, _SECTION_STOP_RE.flags],
            "md_table_divider": [_MD_TABLE_DIVIDER_RE.pattern, _MD_TABLE_DIVIDER_RE.flags],
            "body_url": [_BODY_URL_RE.pattern, _BODY_URL_RE.flags],
            "http_url": [_HTTP_URL_RE.pattern, _HTTP_URL_RE.flags],
            "date_mm_yyyy": [_DATE_MM_YYYY_RE.pattern, _DATE_MM_YYYY_RE.flags],
            "number_token": [_NUMBER_TOKEN_RE.pattern, _NUMBER_TOKEN_RE.flags],
            "quantity_parts": [_QUANTITY_PARTS_RE.pattern, _QUANTITY_PARTS_RE.flags],
            "star_excluded_heading": [_STAR_EXCLUDED_HEADING_RE.pattern, _STAR_EXCLUDED_HEADING_RE.flags],
            "star_story_start": [_STAR_STORY_START_RE.pattern, _STAR_STORY_START_RE.flags],
            "list_item_prefix": [_LIST_ITEM_PREFIX_RE.pattern, _LIST_ITEM_PREFIX_RE.flags],
            "benign_contract": [[p.pattern, p.flags] for p in _BENIGN_OUTPUT_CONTRACT_PATTERNS],
            "invented_metric": [_INVENTED_METRIC_CLAIM_RE.pattern, _INVENTED_METRIC_CLAIM_RE.flags],
        },
        "domain_expectation_keys": sorted(DOMAIN_EXPECTATION_KEYS),
        "archetypes": list(ARCHETYPES),
        "prompts": GENERATION_PROMPTS,
    }
    payload = mod_src + star_src + json.dumps(deps, sort_keys=True)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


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
