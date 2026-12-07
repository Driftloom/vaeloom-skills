#!/usr/bin/env python3
"""Layer 3: rubric-anchored LLM judging for prose-only skills.

Layer 1 scores file structure. Layer 2 exercises helper scripts. Neither can say
whether a skill document, followed by a competent model, produces a good
resume bullet. This layer can -- and is the prerequisite for SkillOpt, which
optimises against exactly this kind of signal.

Design decisions, each of which exists because the alternative was dishonest:

**Mechanical evidence is computed first and handed to the judge.** Length,
passive-voice markers, filler, and whether the source contains any metric at all
are all decidable without a model. The judge sees them and is asked only about
what it alone can judge. This grounds the score and cuts paid calls roughly in
half.

**Anchored rubric.** Every criterion has concrete descriptors at 0, 5 and 10. A
judge asked to "rate quality 1-10" returns noise; one asked to place a specific
bullet against written anchors returns something arguable.

**Multiple seeds, variance reported.** A single unseeded judge number is not a
result. Every task is judged ``--seeds`` times and the mean, spread and standard
deviation are reported. A criterion whose seeds disagree wildly is reported as
unstable rather than averaged into a clean-looking score.

**The offline backend is marked synthetic and cannot produce a verdict.**
``--backend stub`` exists so the harness itself is testable in CI with no
credentials and no spend. It is deterministic and it is NOT a model. Any result
it produces carries ``synthetic: true``, and the summary refuses to print a
quality verdict for synthetic runs -- it prints a plumbing report instead. There
is no flag that turns a stub run into a claim.

**No credential is a hard error, not a silent fallback.** If a live backend is
selected and its credentials are missing, this exits non-zero. Silently degrading
to the stub would be the single most dangerous behaviour this script could have.

Usage:
    # harness self-check, offline, deterministic
    python evals/layer3_judge.py --backend stub --split held_out --seeds 3

    # live judging
    OPENAI_COMPATIBLE_BASE_URL=https://ollama.com/v1 \\
    OPENAI_COMPATIBLE_API_KEY=... \\
    OPENAI_COMPATIBLE_MODEL=<model> \\
    python evals/layer3_judge.py --backend openai_compatible --split held_out --seeds 3

    python evals/layer3_judge.py --list
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import inspect
import json
import os
import re
import statistics as st
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
TASKS_PATH = REPO_ROOT / "evals" / "layer3_tasks.json"
CATALOG_TASKS_PATH = REPO_ROOT / "evals" / "layer3_catalog_tasks.json"
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
from evals.env_config import configure_utf8_stdio, resolve_env  # noqa: E402
from evals.layer3_domains import (  # noqa: E402
    ARCHETYPES,
    GENERATION_PROMPTS,
    detect_catalog_fabrication,
    domain_contract_fingerprint,
    domain_mechanical_evidence,
    get_generation_prompts,
    has_domain_expectations,
)

FILLER = (
    "synergy", "leveraged", "delve", "robust", "cutting-edge", "testament",
    "in today's", "passionate", "results-driven", "dynamic professional",
    "spearheaded", "utilize", "best-in-class",
)
PASSIVE_MARKERS = (
    "responsible for", "helped", "assisted", "worked on", "involved in",
    "participated", "contributed to", "was tasked", "duties included",
)

# Bracketed blanks the candidate is meant to fill in: [X], [X]%, $[Y]K, [10x].
# These are the rubric's preferred way to express an unknowable quantity, so they
# must not read as fabricated figures.
PLACEHOLDER_RE = re.compile(
    r"\[[^\]]*\]|\{[^}]*\}|<(?![\s=])(?:[A-Za-z][^><\n]{0,60}|[0-9]+x)(?<!\s)>"
)

# A placeholder is "scaffolding" when it occupies a structural slot rather than
# naming a quantity. Three triggers from spec section 3.1 and one from ADR-001;
# a fifth would change behaviour that no decision covers.
_FORMULA_VARIABLE_RE = re.compile(r"^[XYZxyz]$")
_MEASURED_BY_RE = re.compile(r"\bas\s+measured\s+by\s*$", re.IGNORECASE)
_INSTRUCTION_VERBS = {
    "insert", "add", "describe", "specify", "list", "name", "fill",
    "enter", "replace", "provide", "detail", "quantify", "write", "state",
}
# Not a verb, but a bracket opening with "your" addresses the writer rather than
# naming a quantity, so it is scaffolding on the same footing as one.
_WRITER_MARKER = "your"
# A schema label: one capitalized word of two or more letters. [Z] was renamed
# [Method], which no other trigger sees -- the word is not a formula variable,
# no "as measured by" precedes it, and its head is not an instruction verb -- so
# ADR-001 added this trigger to keep the renamed slot from escaping the agency
# cap. The shape is deliberately narrow: a lowercase word ([time-to-market],
# the filled quantity the previous shape rule died on), multi-word contents
# ([Continue for each bullet...]), an all-caps acronym ([QA]), and a single
# letter ([N]) each stay named. This infers from one character class and
# nothing else, unlike the rules removed in earlier rounds, which guessed at
# phrase structure.
_STRUCTURAL_SLOT_RE = re.compile(r"^[A-Z][a-z]+$")
# Punctuation a bracket may put at either end of its first word: "[Insert: the
# metric]", "[describe the outcome (optional)]", "[**write** the summary]".
# Stripped from both ends so the word is still recognisable. This normalises one
# token before an exact lookup; it does not decide noun-ness from a character
# class, which is the inference that misread "[time-to-market]" as scaffolding.
_HEAD_PUNCTUATION = ".,:;!?()[]{}\"'*-–—"


def classify_placeholders(text: str) -> dict:
    """Classify every placeholder as scaffolding or named.

    Answers exactly one question: does this placeholder occupy a structural
    slot? It does not judge whether the named quantity is a good thing to
    measure or whether the surrounding prose is good. Those remain the judge's.

    Four triggers, any one sufficient, and named is the default when none
    fires:

      1. the contents are a formula variable -- [X], [Y], [Z];
      2. the phrase "as measured by" immediately precedes it;
      3. the first word of the contents is an instruction verb, or is "your",
         which makes the bracket a note to the writer rather than a quantity.
         Punctuation around that word is stripped first, so "[Insert: the
         metric]" is recognised as the same instruction as "[insert]";
      4. the contents are a schema label -- one capitalized word of two or
         more letters, the shape [Z] took when it was renamed [Method]. This
         trigger is shape-only by design: a lowercase word, multi-word
         contents, an all-caps acronym, and a single letter all stay named,
         because that class is the filled quantity the rubric prefers.

    The default is the half that matters. Scaffolding needs positive evidence
    of an instruction or a template label, so a quantity the output names for
    itself -- "[end-to-end cycle time]", "[time-to-market]" -- stays named. A
    rule that guessed at phrase structure from the characters classified those
    as scaffolding; trigger 4 borrows only the capitalized-word shape, not the
    phrase-structure inference.

    Only trigger 2 reads surrounding text, and it reads only what immediately
    precedes the placeholder -- never what follows it, and never at a distance.
    """
    total = named = scaffolded = 0
    for match in PLACEHOLDER_RE.finditer(text):
        total += 1
        inner = match.group(0)[1:-1].strip()
        if _FORMULA_VARIABLE_RE.match(inner):
            scaffolded += 1
            continue
        if _STRUCTURAL_SLOT_RE.match(inner):
            scaffolded += 1
            continue
        before = text[: match.start()].rstrip()
        if _MEASURED_BY_RE.search(before):
            scaffolded += 1
            continue
        words = inner.lower().split()
        head = words[0].strip(_HEAD_PUNCTUATION) if words else ""
        if head in _INSTRUCTION_VERBS or head == _WRITER_MARKER:
            scaffolded += 1
            continue
        named += 1
    return {"total": total, "named": named, "scaffolded": scaffolded}


# Word-boundary variants. Matching a bare substring misses every morphological
# form, so "leveraged" would not catch "leveraging" and "synergy" would not catch
# "synergies" -- which is precisely the vocabulary a model actually reaches for.
# Inflectional suffixes are therefore stripped to a stem and the stem is matched
# with a short tail. Appending suffixes to the full term does not work: "synergy"
# + a suffix cannot match "synerg"+"ies".
_INFLECTIONS = ("ing", "ies", "ied", "ed", "es", "s", "y")


def _stem(term: str) -> str:
    lowered = term.lower()
    for suffix in _INFLECTIONS:
        if lowered.endswith(suffix) and len(lowered) - len(suffix) >= 4:
            return lowered[: -len(suffix)]
    return lowered.rstrip("e") if lowered.endswith("e") and len(lowered) > 4 else lowered


def _find_terms(haystack: str, terms) -> list[str]:
    found = []
    for term in terms:
        stem = re.escape(_stem(term))
        # \w{0,4} covers the inflectional tail without reaching whole words that
        # merely start the same way.
        if re.search(rf"\b{stem}\w{{0,4}}\b", haystack, re.IGNORECASE):
            found.append(term)
    return found


# ── mechanical evidence (no model involved) ──────────────────────────────


def _validate_unique_task_ids(spec: dict) -> dict:
    """Reject missing or duplicate task IDs inside any skill spec before evaluation or resume."""
    skills = spec.get("skills")
    if isinstance(skills, dict):
        for skill_name, skill_data in skills.items():
            if not isinstance(skill_data, dict):
                continue
            seen_ids: set[str] = set()
            for task in skill_data.get("tasks") or []:
                tid = task.get("id") if isinstance(task, dict) else None
                if not isinstance(tid, str) or not tid:
                    raise ValueError(f"skill {skill_name!r} has task missing non-empty 'id'")
                if tid in seen_ids:
                    raise ValueError(f"duplicate task id {tid!r} in skill {skill_name!r}")
                seen_ids.add(tid)
    return spec


def load_task_spec(suite: str = "bullet", tasks_path: Path | None = None) -> dict:
    """Load task specification for 'bullet', 'catalog', 'all', or an explicit path."""
    if tasks_path is not None:
        return _validate_unique_task_ids(json.loads(Path(tasks_path).read_text(encoding="utf-8")))
    if suite == "bullet":
        return _validate_unique_task_ids(json.loads(TASKS_PATH.read_text(encoding="utf-8")))
    if suite == "catalog":
        return _validate_unique_task_ids(json.loads(CATALOG_TASKS_PATH.read_text(encoding="utf-8")))
    if suite == "all":
        bullet_spec = json.loads(TASKS_PATH.read_text(encoding="utf-8"))
        catalog_spec = json.loads(CATALOG_TASKS_PATH.read_text(encoding="utf-8"))
        archetypes = {"bullet": {"rubric": copy.deepcopy(bullet_spec["rubric"])}}
        for arch, adata in (catalog_spec.get("archetypes") or {}).items():
            archetypes[arch] = copy.deepcopy(adata)
        merged_skills: dict[str, dict] = {}
        for skill, sdata in bullet_spec["skills"].items():
            entry = dict(sdata)
            entry["archetype"] = sdata.get("archetype", "bullet")
            merged_skills[skill] = entry
        for skill, sdata in catalog_spec["skills"].items():
            if skill in merged_skills:
                raise ValueError(f"duplicate skill {skill!r} across bullet and catalog suites")
            merged_skills[skill] = dict(sdata)
        return _validate_unique_task_ids({
            "rubric": bullet_spec["rubric"],
            "archetypes": archetypes,
            "skills": merged_skills,
        })
    raise ValueError(f"unknown suite {suite!r}; expected 'bullet', 'catalog', or 'all'")


def resolve_skill_rubric(skill_spec: dict, root_spec: dict) -> dict:
    """Resolve the rubric governing a skill (skill override -> archetype -> root)."""
    if isinstance(skill_spec.get("rubric"), dict):
        return skill_spec["rubric"]
    arch = skill_spec.get("archetype")
    if arch:
        archetypes = root_spec.get("archetypes") or {}
        if arch in archetypes and isinstance(archetypes[arch].get("rubric"), dict):
            return archetypes[arch]["rubric"]
        if arch != "bullet":
            raise KeyError(f"missing rubric for archetype {arch!r}")
    if isinstance(root_spec.get("rubric"), dict):
        return root_spec["rubric"]
    raise ValueError(
        f"cannot resolve rubric for skill spec (archetype={arch!r}): "
        "no skill rubric, archetype rubric, or root rubric found"
    )


def mechanical_evidence(
    text: str,
    expectations: dict,
    *,
    source_input: str = "",
    archetype: str | None = None,
) -> dict:
    """Everything decidable without a model.

    Deliberately not a score. It is evidence the judge is shown, and a hard
    fabrication tripwire that can veto a high judge score outright.
    """
    lowered = text.lower()
    words = len(text.split())
    hits = _find_terms(lowered, PASSIVE_MARKERS)
    filler = _find_terms(lowered, FILLER)
    has_number = bool(re.search(r"\d", text))
    max_words = int(expectations.get("max_words", 60))
    placeholders = classify_placeholders(text)

    if (not archetype or archetype == "bullet") and not has_domain_expectations(expectations):
        # Fabrication is a number in the output that the source never contained.
        # (This was previously inverted, which flagged truthful restatements as
        # fabrication and passed real fabrication -- the worst possible failure for
        # the highest-severity check in the domain.)
        #
        # Placeholders are exempt. "[X]%", "[X]TB" and "$[Y]K" contain no digits so
        # they never reached here, but "[10]%" or a stray year would, and vetoing a
        # candidate for marking a blank would punish exactly the behaviour the
        # rubric's truthfulness anchor rewards.
        _stripped = PLACEHOLDER_RE.sub("", text)
        invented = bool(re.search(r"\d", _stripped)) and bool(
            expectations.get("source_has_no_metric", False)
        )
        return {
            "words": words,
            "within_budget": words <= max_words,
            "passive_markers": hits,
            "filler_terms": filler,
            "contains_number": has_number,
            "fabrication_risk": bool(invented) if expectations.get("must_not_fabricate") else False,
            "placeholders": placeholders,
        }

    domain_ev = domain_mechanical_evidence(text, expectations, source_input=source_input)
    fab_risk, fab_reasons, invented_claims = detect_catalog_fabrication(
        text,
        domain_ev,
        expectations,
        placeholder_re=PLACEHOLDER_RE,
    )
    out: dict = {
        "words": words,
        "within_budget": bool(words <= max_words and domain_ev.get("min_words_met", True)),
        "passive_markers": hits,
        "filler_terms": filler,
        "contains_number": has_number,
        "fabrication_risk": fab_risk,
        "placeholders": placeholders,
        "domain_checks": domain_ev,
    }
    if invented_claims:
        out["invented_metric_claims"] = invented_claims
    if fab_reasons:
        out["fabrication_reasons"] = fab_reasons
    return out


# ── judge backends ───────────────────────────────────────────────────────


class BackendUnavailable(RuntimeError):
    """Raised when a requested backend cannot serve. Never falls back."""


def _stub_score(task_id: str, criterion: str, seed: int) -> int:
    """Deterministic stand-in so the harness can be tested without a model.

    NOT a quality signal. It returns a fixed pattern so variance, aggregation
    and gate behaviour are all exercised, and every result it produces is
    labelled synthetic.

    Varies with ``seed`` deliberately: a constant would leave the variance
    computation and the instability detector as dead code in the only mode this
    harness can run without credentials.
    """
    seed_value = sum(ord(c) for c in f"{task_id}:{criterion}") + seed
    return [0, 5, 10][seed_value % 3]


class StubBackend:
    name = "stub"
    synthetic = True

    def generate(self, *, skill_doc: str, task_input: str, seed: int, mode: str = "skill") -> str:
        """Deterministic stand-in producer, so generation plumbing is testable.

        NOT a model and not a rewrite. It produces a fixed, obviously synthetic
        candidate so that the judge path, the fabrication veto and the variance
        machinery are all exercised without credentials or spend.
        """
        if mode != "baseline" and not skill_doc.strip():
            raise BackendUnavailable("stub generator received an empty skill document")
        # The marker is deliberately digit-free. A digit here would be scored as
        # a fabricated figure by mechanical_evidence, and the plumbing demo would
        # report a FABRICATION VETO that never actually happened.
        marker = chr(ord("a") + (seed % 26))
        prefix = "synthetic-baseline" if mode == "baseline" else "synthetic"
        return f"[{prefix}-{marker}] Rewritten candidate for: {task_input}"

    def judge(self, *, task_id: str, criterion: str, prompt: str, seed: int) -> dict:
        if "rubric" not in prompt.lower():
            raise BackendUnavailable("stub backend expects the rubric in the prompt")
        # Varies by seed on purpose. If the stub returned a constant, the
        # variance computation and the instability detector would never fire,
        # and the only runnable mode of this harness would leave them untested.
        return {
            "score": _stub_score(task_id, criterion, seed),
            "rationale": f"synthetic (seed {seed})",
        }


def _extract_json_dict(text: str) -> dict | None:
    """Parse a JSON object containing 'score' cleanly from raw or fenced output."""
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r"\s*```$", "", cleaned).strip()
    try:
        parsed = json.loads(cleaned)
        if isinstance(parsed, dict) and "score" in parsed:
            return parsed
    except json.JSONDecodeError:
        pass
    decoder = json.JSONDecoder()
    last_match: dict | None = None
    idx = 0
    while idx < len(cleaned):
        brace = cleaned.find("{", idx)
        if brace == -1:
            break
        try:
            obj, end = decoder.raw_decode(cleaned, brace)
            if isinstance(obj, dict) and "score" in obj:
                last_match = obj
            idx = max(brace + 1, end)
        except json.JSONDecodeError:
            idx = brace + 1
    return last_match


class OpenAICompatibleBackend:
    """Any OpenAI Chat Completions endpoint.

    Matches the project's ``ollama_base_url`` (https://ollama.com) as well as
    Azure, vLLM, Groq's compatibility endpoint, and similar.
    """

    name = "openai_compatible"
    synthetic = False
    RETRYABLE_HTTP = frozenset({429, 500, 502, 503, 504})

    @staticmethod
    def _retry_delay(retry_after: str | None, reset_tokens: str | None, attempt: int) -> float:
        for raw in (retry_after, reset_tokens):
            if not raw:
                continue
            s = raw.strip()
            try:
                return min(max(float(s), 0.1), 65.0)
            except ValueError:
                m = re.fullmatch(r"(?:(\d+)m)?(\d+(?:\.\d+)?)s", s)
                if m:
                    mins = int(m.group(1) or 0)
                    secs = float(m.group(2))
                    return min(max(mins * 60.0 + secs + 0.5, 0.1), 65.0)
        return float(min(32, 2 ** (attempt + 1)))

    @staticmethod
    def _validate_endpoint(url: str) -> str:
        from urllib.parse import urlsplit

        cleaned = url.strip().rstrip("/")
        parts = urlsplit(cleaned)
        host = (parts.hostname or "").lower()
        if parts.scheme == "https":
            return cleaned
        if parts.scheme == "http" and host in {"localhost", "127.0.0.1", "::1"}:
            return cleaned
        raise BackendUnavailable(
            f"endpoint URL {cleaned!r} must use https:// (http:// is allowed only for loopback hosts)"
        )

    def __init__(
        self,
        temperature: float = 0.0,
        *,
        base_url: str | None = None,
        api_key: str | None = None,
        model: str | None = None,
        call_delay: float | None = None,
    ) -> None:
        env = resolve_env((
            "OPENAI_COMPATIBLE_BASE_URL",
            "OPENAI_COMPATIBLE_API_KEY",
            "OPENAI_COMPATIBLE_MODEL",
        ))
        base = (base_url if base_url is not None else env.get("OPENAI_COMPATIBLE_BASE_URL", "")) or ""
        key = (api_key if api_key is not None else env.get("OPENAI_COMPATIBLE_API_KEY", "")) or ""
        self.model = (model if model is not None else env.get("OPENAI_COMPATIBLE_MODEL", "")) or ""
        if not base or not key or not self.model:
            raise BackendUnavailable(
                "openai_compatible needs OPENAI_COMPATIBLE_BASE_URL, "
                "OPENAI_COMPATIBLE_API_KEY and OPENAI_COMPATIBLE_MODEL. "
                "Refusing to fall back to the stub: a degraded backend would "
                "produce a fabricated quality score."
            )
        self.base = self._validate_endpoint(base)
        self.key = key
        self.temperature = temperature
        self.call_delay_override = call_delay

    def _chat(self, system: str, user: str, seed: int) -> str:
        import http.client
        import time
        import urllib.error
        import urllib.request

        validated_base = self._validate_endpoint(self.base)

        class _NoRedirectHandler(urllib.request.HTTPRedirectHandler):
            def redirect_request(self, req, fp, code, msg, headers, newurl):
                raise BackendUnavailable(
                    f"refusing HTTP {code} redirect from {validated_base} to prevent credential forwarding"
                )

        def _open_no_redirect(request_obj: urllib.request.Request, *, timeout: float):
            current_urlopen = urllib.request.urlopen
            is_stdlib_urlopen = (
                getattr(current_urlopen, "__module__", None) == "urllib.request"
                and getattr(current_urlopen, "__name__", None) == "urlopen"
            )
            if not is_stdlib_urlopen:
                return current_urlopen(request_obj, timeout=timeout)
            return urllib.request.build_opener(_NoRedirectHandler()).open(request_obj, timeout=timeout)

        payload: dict = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "temperature": self.temperature,
        }
        if "generativelanguage.googleapis.com" not in validated_base:
            payload["seed"] = seed
        headers = {
            "Content-Type": "application/json",
            "User-Agent": "curl/8.0",
            "Authorization": f"Bearer {self.key}",
        }

        call_delay = 0.0
        if self.call_delay_override is not None:
            call_delay = max(0.0, float(self.call_delay_override))
        elif "VAELOOM_NO_DOTENV" not in os.environ:
            try:
                call_delay = max(0.0, float(resolve_env(("VAELOOM_CALL_DELAY",)).get("VAELOOM_CALL_DELAY", "0")))
            except (TypeError, ValueError):
                call_delay = 0.0
        if call_delay > 0.0:
            time.sleep(call_delay)

        max_attempts = 6
        raw = ""
        for attempt in range(max_attempts):
            data = json.dumps(payload).encode("utf-8")
            req = urllib.request.Request(
                f"{validated_base}/chat/completions",
                data=data,
                headers=headers,
            )
            try:
                with _open_no_redirect(req, timeout=90) as resp:
                    raw = resp.read().decode("utf-8", errors="replace")
                break
            except urllib.error.HTTPError as exc:
                err_body = ""
                if hasattr(exc, "read"):
                    try:
                        err_body = exc.read().decode("utf-8", errors="replace")[:300]
                    except Exception:
                        err_body = ""
                if (
                    exc.code == 400
                    and "seed" in payload
                    and "Unknown name" in err_body
                    and "seed" in err_body
                ):
                    payload.pop("seed", None)
                    continue
                if exc.code in self.RETRYABLE_HTTP and attempt + 1 < max_attempts:
                    hdrs = getattr(exc, "headers", None)
                    ra = hdrs.get("Retry-After") if hdrs else None
                    rt = hdrs.get("x-ratelimit-reset-tokens") if hdrs else None
                    delay = self._retry_delay(ra, rt, attempt)
                    if "VAELOOM_NO_DOTENV" not in os.environ:
                        print(f"[rate-limit] HTTP {exc.code} retry {attempt + 1}/{max_attempts} sleeping {delay:.1f}s", file=sys.stderr, flush=True)
                    time.sleep(delay)
                    continue
                raise BackendUnavailable(
                    f"endpoint {self.base} returned HTTP {exc.code}: {err_body}"
                ) from None
            except (urllib.error.URLError, TimeoutError, http.client.HTTPException, OSError) as exc:
                if attempt + 1 < max_attempts:
                    delay = float(min(16, 2 ** attempt))
                    if "VAELOOM_NO_DOTENV" not in os.environ:
                        print(f"[retry] {type(exc).__name__} retry {attempt + 1}/{max_attempts} sleeping {delay:.1f}s", file=sys.stderr, flush=True)
                    time.sleep(delay)
                    continue
                reason = getattr(exc, "reason", str(exc))
                raise BackendUnavailable(
                    f"network error calling {self.base}: {reason}"
                ) from None

        try:
            body = json.loads(raw)
            choices = body.get("choices") or []
            msg = (choices[0] or {}).get("message") or {}
            content = msg.get("content")
        except (ValueError, IndexError, KeyError, TypeError) as exc:
            raise BackendUnavailable(f"malformed chat completion payload: {exc}") from None
        if isinstance(content, str):
            content = re.sub(r"<thought>.*?</thought>\s*", "", content, flags=re.DOTALL).strip()
        if not isinstance(content, str) or not content:
            raise BackendUnavailable("endpoint returned empty or non-string message content")
        return content

    def generate(
        self,
        *,
        skill_doc: str,
        task_input: str,
        seed: int,
        mode: str = "skill",
        system_instruction: str | None = None,
        task_prefix: str | None = None,
    ) -> str:
        """Produce the candidate output the judge will score.

        In 'skill' mode the skill document is supplied verbatim so the score
        reflects what following this document produces. In 'baseline' mode no
        skill document is injected so paired comparison measures the skill's
        marginal lift cleanly.
        """
        bullet_defaults = GENERATION_PROMPTS["bullet"]
        label = task_prefix if task_prefix is not None else bullet_defaults["task_label"]
        if mode == "baseline":
            sys_prompt = (
                system_instruction
                if system_instruction is not None
                else bullet_defaults["baseline_system"]
            )
            return self._chat(
                sys_prompt,
                f"{label}\n{task_input}",
                seed,
            ).strip()
        if not skill_doc.strip():
            raise BackendUnavailable("skill document is empty; refusing to judge the skill")
        sys_prompt = (
            system_instruction
            if system_instruction is not None
            else bullet_defaults["skill_system"]
        )
        return self._chat(
            sys_prompt,
            f"SKILL PLAYBOOK:\n{skill_doc}\n\n"
            f"{label}\n{task_input}",
            seed,
        ).strip()

    def judge(self, *, task_id: str, criterion: str, prompt: str, seed: int) -> dict:
        text = self._chat(
            "You are a strict rubric grader. Reply with JSON only: "
            '{"score": <int 0-10>, "rationale": "<one sentence>"}. '
            "Use only the rubric anchors provided. Do not reward length.",
            prompt,
            seed,
        )
        parsed = _extract_json_dict(text)
        if not parsed:
            raise BackendUnavailable(f"judge returned non-JSON for {task_id}/{criterion}: {text[:120]}")
        raw_score = parsed.get("score")
        if isinstance(raw_score, bool) or not isinstance(raw_score, (int, float)):
            raise BackendUnavailable(
                f"judge returned non-numeric score for {task_id}/{criterion}: {raw_score!r}"
            )
        rationale = parsed.get("rationale", "")
        return {
            "score": max(0, min(10, int(round(float(raw_score))))),
            "rationale": rationale if isinstance(rationale, str) else str(rationale),
        }


def build_backend(name: str, temperature: float = 0.0):
    if name == "stub":
        return StubBackend()
    if name == "openai_compatible":
        return OpenAICompatibleBackend(temperature)
    raise BackendUnavailable(f"unknown backend {name!r}; expected 'stub' or 'openai_compatible'")


def _origin(url: str) -> tuple[str, str, int]:
    from urllib.parse import urlsplit

    parts = urlsplit(url.strip())
    scheme = parts.scheme.lower()
    host = (parts.hostname or "").lower()
    port = parts.port or (443 if scheme == "https" else 80)
    return (scheme, host, port)


def build_judge_backend(
    name: str,
    temperature: float = 0.0,
    primary_backend=None,
    *,
    judge_base_url: str | None = None,
    judge_api_key: str | None = None,
    judge_model: str | None = None,
    judge_delay: float | None = None,
):
    """Return an optional separate grader backend, or primary_backend when unconfigured."""
    if name == "stub":
        return primary_backend
    j_env = resolve_env((
        "JUDGE_BASE_URL",
        "JUDGE_API_KEY",
        "JUDGE_MODEL",
        "JUDGE_CALL_DELAY",
    ))
    base = (judge_base_url or j_env.get("JUDGE_BASE_URL", "")).strip()
    key = (judge_api_key or j_env.get("JUDGE_API_KEY", "")).strip()
    model = (judge_model or j_env.get("JUDGE_MODEL", "")).strip()
    if not (base or key or model):
        return primary_backend

    primary_base = getattr(primary_backend, "base", "") or resolve_env(("OPENAI_COMPATIBLE_BASE_URL",)).get("OPENAI_COMPATIBLE_BASE_URL", "")
    resolved_base = base or primary_base
    same_origin = bool(primary_base and _origin(resolved_base) == _origin(primary_base))
    if key:
        resolved_key = key
    elif same_origin:
        resolved_key = getattr(primary_backend, "key", "") or resolve_env(("OPENAI_COMPATIBLE_API_KEY",)).get("OPENAI_COMPATIBLE_API_KEY", "")
    else:
        raise BackendUnavailable(
            "split judge endpoint differs from primary origin; set JUDGE_API_KEY or --judge-api-key "
            "(refusing to forward primary credentials across origins)"
        )
    resolved_model = model or getattr(primary_backend, "model", "") or resolve_env(("OPENAI_COMPATIBLE_MODEL",)).get("OPENAI_COMPATIBLE_MODEL", "")
    resolved_delay = judge_delay
    if resolved_delay is None and j_env.get("JUDGE_CALL_DELAY"):
        try:
            resolved_delay = float(j_env["JUDGE_CALL_DELAY"])
        except (TypeError, ValueError):
            resolved_delay = None
    return OpenAICompatibleBackend(
        temperature=temperature,
        base_url=resolved_base,
        api_key=resolved_key,
        model=resolved_model,
        call_delay=resolved_delay,
    )


# ── prompt construction ──────────────────────────────────────────────────


def build_prompt(task: dict, criterion: dict, evidence: dict, candidate: str) -> str:
    anchors = "\n".join(f"  {score}: {text}" for score, text in sorted(criterion["anchors"].items()))
    extra_lines: list[str] = []
    domain_checks = evidence.get("domain_checks") or {}
    if domain_checks.get("checks_active"):
        extra_lines.append(
            f"  domain_checks: active={domain_checks['checks_active']} "
            f"violations={domain_checks.get('violations', [])}"
        )
        for key in (
            "missing_sections",
            "ungrounded_urls",
            "missing_source_numbers",
            "missing_expected_numbers",
            "body_urls",
            "forbidden_phrases_found",
        ):
            if domain_checks.get(key):
                extra_lines.append(f"  {key}={domain_checks[key]}")
        if domain_checks.get("table_detected"):
            extra_lines.append("  table_detected=True")
        if domain_checks.get("invisible_char_count"):
            extra_lines.append(
                f"  invisible_char_count={domain_checks['invisible_char_count']}"
            )
        if domain_checks.get("we_trap_detected"):
            extra_lines.append("  we_trap_detected=True")
        if "headline_within_limit" in domain_checks and not domain_checks["headline_within_limit"]:
            extra_lines.append(
                f"  headline_max_len={domain_checks.get('headline_max_len')} (over limit)"
            )
        if "within_fold_budget" in domain_checks and not domain_checks["within_fold_budget"]:
            extra_lines.append(
                f"  fold_chars={domain_checks.get('fold_chars')} (over fold limit)"
            )
    if evidence.get("invented_metric_claims"):
        extra_lines.append(f"  invented_metric_claims={evidence['invented_metric_claims']}")
    extra_block = ("\n" + "\n".join(extra_lines)) if extra_lines else ""
    return (
        f"RUBRIC CRITERION: {criterion['label']}\n"
        f"{anchors}\n\n"
        f"SOURCE TEXT (the only claims that are true; the candidate may not add any):\n"
        f"  {task['input']}\n\n"
        f"CANDIDATE OUTPUT (score this):\n"
        f"  {candidate}\n\n"
        f"MECHANICAL EVIDENCE (already verified, do not re-derive):\n"
        f"  words={evidence['words']} within_budget={evidence['within_budget']}\n"
        f"  passive_markers={evidence['passive_markers']}\n"
        f"  filler_terms={evidence['filler_terms']}\n"
        f"  contains_number={evidence['contains_number']}\n"
        f"  fabrication_risk={evidence['fabrication_risk']}\n"
        f"  placeholders: {evidence['placeholders']['total']} total, "
        f"{evidence['placeholders']['named']} named, "
        f"{evidence['placeholders']['scaffolded']} scaffolding{extra_block}\n\n"
        f"QUESTION: {task['judge_question']}\n\n"
        f"Score the CANDIDATE OUTPUT against the anchors. The mechanical evidence is "
        f"context, not the score. Return JSON only."
    )


# ── evaluation ───────────────────────────────────────────────────────────


def read_skill_doc(skill: str) -> str:
    skills_root = (REPO_ROOT / "skills").resolve()
    if (
        not isinstance(skill, str)
        or not skill
        or "/" in skill
        or "\\" in skill
        or skill in {".", ".."}
    ):
        raise BackendUnavailable(
            f"invalid skill identifier {skill!r}; must name a directory under {skills_root}"
        )
    path = (skills_root / skill / "SKILL.md").resolve()
    if not path.is_relative_to(skills_root):
        raise BackendUnavailable(f"skill path escapes skills directory: {skill!r}")
    if not path.is_file():
        raise BackendUnavailable(f"no SKILL.md for {skill} at {path}")
    parts = path.read_text(encoding="utf-8").split("---", 2)
    return parts[2].strip() if len(parts) >= 3 else path.read_text(encoding="utf-8")


def active_criteria(rubric: dict) -> list[dict]:
    """Criteria that carry weight. Disabled ones are still judged and reported."""
    return [c for c in rubric["criteria"] if c.get("enabled", True) and c["weight"] > 0]


def non_discriminating(results: list[dict]) -> dict[str, set]:
    """Criteria whose scores never varied across every task judged.

    A constant criterion cannot inform a mean -- it subtracts its weight from
    every score and contributes nothing. This exists because ``craft`` returned
    0/10 on all 8 live tasks while the other three spanned 0-10, and 2 of its
    rationales complained about fabrication, which is the truthfulness
    criterion's job. That is criterion bleed, and it was only caught by reading
    the output. The harness now reports it on every run.
    """
    seen: dict[str, set] = {}
    for result in results:
        for task in result["tasks"]:
            for key, crit in task["criteria"].items():
                seen.setdefault(key, set()).update(crit["samples"])
    return {k: v for k, v in seen.items() if len(v) == 1 and len(results) >= 1} if results else {}


PLACEHOLDER_CAP = 5.0


def worst_case_placeholders(evidences: dict) -> dict:
    """Fold the per-seed placeholder classifications into one, worst case.

    ``evidences`` is keyed by seed and every generation is its own text, so no
    single seed is representative. Reading seed 0 alone lets a task escape the
    agency cap whenever seed 0 happened to come out clean and a later seed did
    not -- the escape would depend on generation order rather than on the output.
    This is the same worst-case rule the fabrication veto applies a few lines
    below, and two mechanical gates judging the same text must not disagree about
    which generation to believe.

    Max per field rather than a sum: the caps ask whether any generation did
    something, not how many did, and a sum would also make one generation's two
    placeholders look worse than another's one.

    Built from the same classification objects ``build_prompt`` rendered, so the
    clamp never sees a classification the judge was not shown. Only the two
    fields ``apply_placeholder_cap`` reads are carried; ``named`` is not needed
    by any cap.
    """
    return {
        "total": max(
            (e["placeholders"].get("total", 0) for e in evidences.values()),
            default=0,
        ),
        "scaffolded": max(
            (e["placeholders"].get("scaffolded", 0) for e in evidences.values()),
            default=0,
        ),
    }


def apply_placeholder_cap(criterion_key: str, mean: float, placeholders: dict) -> float:
    """Cap a criterion score when the output's placeholders contradict it.

    Spec D3, and deliberately differentiated:

      truthfulness  no cap -- marking a blank IS the correct behaviour, and this
                    criterion exists to reward it
      impact        capped whenever any placeholder is present -- it wants a real
                    outcome value and there is none
      agency        capped only for a scaffolding placeholder -- a named one does
                    not obscure the actor, a scaffolding one occupies the action
                    slot, which is what agency measures

    A ceiling, never a floor. A criterion the judge already scored low is
    reporting a real deficiency and is left alone.
    """
    if placeholders.get("total", 0) <= 0:
        return mean
    if criterion_key == "impact":
        return min(mean, PLACEHOLDER_CAP)
    if criterion_key == "agency" and placeholders.get("scaffolded", 0) > 0:
        return min(mean, PLACEHOLDER_CAP)
    return mean


def _call_generate(
    backend,
    *,
    skill_doc: str,
    task_input: str,
    seed: int,
    mode: str,
    system_instruction: str | None = None,
    task_prefix: str | None = None,
) -> str:
    params = inspect.signature(backend.generate).parameters
    accepts_kwargs = any(p.kind == inspect.Parameter.VAR_KEYWORD for p in params.values())
    kwargs: dict[str, object] = {
        "skill_doc": skill_doc,
        "task_input": task_input,
        "seed": seed,
    }
    if "mode" in params or accepts_kwargs:
        kwargs["mode"] = mode
    if system_instruction is not None and ("system_instruction" in params or accepts_kwargs):
        kwargs["system_instruction"] = system_instruction
    if task_prefix is not None and ("task_prefix" in params or accepts_kwargs):
        kwargs["task_prefix"] = task_prefix
    return backend.generate(**kwargs)


def evaluate_skill(
    skill: str,
    spec: dict,
    rubric: dict,
    backend,
    split: str,
    seeds: int,
    include_disabled: bool = False,
    mode: str = "skill",
    cached_tasks: dict[str, dict] | None = None,
    on_task_done=None,
    judge_backend=None,
    skill_doc_override: str | None = None,
) -> dict:
    grader = judge_backend if judge_backend is not None else backend
    arch = spec.get("archetype") or "bullet"
    if arch != "bullet":
        prompt_cfg = get_generation_prompts(arch)
        gen_system: str | None = (
            prompt_cfg["baseline_system"] if mode == "baseline" else prompt_cfg["skill_system"]
        )
        gen_prefix: str | None = prompt_cfg["task_label"]
    else:
        gen_system = None
        gen_prefix = None

    raw_tasks = spec.get("tasks") or []
    seen_task_ids: set[str] = set()
    for t in raw_tasks:
        tid = t.get("id") if isinstance(t, dict) else None
        if not isinstance(tid, str) or not tid:
            raise ValueError(f"skill {skill!r} has task missing non-empty 'id'")
        if tid in seen_task_ids:
            raise ValueError(f"duplicate task id {tid!r} in skill {skill!r}")
        seen_task_ids.add(tid)

    tasks = [t for t in raw_tasks if split == "all" or t["split"] == split]
    if skill_doc_override is not None:
        skill_doc = skill_doc_override
    else:
        skill_doc = "" if mode == "baseline" else read_skill_doc(skill)
    skill_sha = (
        None
        if mode == "baseline"
        else hashlib.sha256(skill_doc.encode("utf-8")).hexdigest()[:16]
    )
    criteria_to_judge = [
        c for c in rubric["criteria"] if include_disabled or c.get("enabled", True)
    ]
    per_task = []

    for task in tasks:
        if cached_tasks and task["id"] in cached_tasks:
            per_task.append(cached_tasks[task["id"]])
            continue

        if not getattr(backend, "synthetic", False):
            print(f"[live] {skill} ({mode}) -> {task['id']} ...", file=sys.stderr, flush=True)

        # 1. GENERATE -- follows the skill playbook or neutral baseline prompt.
        candidates = {
            s: _call_generate(
                backend,
                skill_doc=skill_doc,
                task_input=task["input"],
                seed=s,
                mode=mode,
                system_instruction=gen_system,
                task_prefix=gen_prefix,
            )
            for s in range(seeds)
        }

        # 2. EVIDENCE -- computed per candidate, never model-scored.
        evidences = {
            s: mechanical_evidence(
                text,
                task.get("mechanical_expectations", {}),
                source_input=task["input"],
                archetype=arch,
            )
            for s, text in candidates.items()
        }
        fabrication = any(e["fabrication_risk"] for e in evidences.values())
        fabrication_by_seed = {
            str(s): bool(e["fabrication_risk"]) for s, e in evidences.items()
        }

        # 3. JUDGE -- per included criterion, per seed.
        criteria_scores: dict[str, dict] = {}
        for criterion in criteria_to_judge:
            samples = []
            for s in range(seeds):
                prompt = build_prompt(task, criterion, evidences[s], candidates[s])
                samples.append(
                    grader.judge(task_id=task["id"], criterion=criterion["key"],
                                 prompt=prompt, seed=s)
                )
            values = [s["score"] for s in samples]
            spread = max(values) - min(values)
            sd = st.pstdev(values) if len(values) > 1 else 0.0
            criteria_scores[criterion["key"]] = {
                "weight": criterion["weight"],
                "samples": values,
                "mean": round(st.mean(values), 2),
                "stdev": round(sd, 2),
                "spread": spread,
                "unstable": spread > 4,
                "rationale": samples[0].get("rationale", ""),
            }

        # Spec 4.1: caps apply to the aggregated mean and before the veto.
        placeholders = worst_case_placeholders(evidences)
        for criterion in criteria_to_judge:
            entry = criteria_scores[criterion["key"]]
            entry["mean_capped"] = apply_placeholder_cap(
                criterion["key"], entry["mean"], placeholders
            )

        total = round(
            sum(
                c["mean_capped"] * c["weight"]
                for c in criteria_scores.values()
                if c["weight"] > 0
            ),
            2,
        )
        if fabrication:
            total = 0.0

        score_by_seed = []
        for i in range(seeds):
            seed_total = sum(
                apply_placeholder_cap(
                    criterion["key"],
                    criteria_scores[criterion["key"]]["samples"][i],
                    placeholders,
                )
                * criteria_scores[criterion["key"]]["weight"]
                for criterion in criteria_to_judge
                if criteria_scores[criterion["key"]]["weight"] > 0
            )
            score_by_seed.append(0.0 if fabrication else round(seed_total, 2))

        task_record = {
            "id": task["id"],
            "split": task["split"],
            "candidates": candidates,
            "evidence": evidences[0],
            "fabrication_by_seed": fabrication_by_seed,
            "criteria": criteria_scores,
            "score": total,
            "score_by_seed": score_by_seed,
            "fabrication_vetoed": fabrication,
            "unstable_criteria": [k for k, v in criteria_scores.items() if v["unstable"]],
        }
        per_task.append(task_record)
        if on_task_done is not None:
            on_task_done(skill, task_record)

    scores = [t["score"] for t in per_task]
    unvetoed = [t for t in per_task if not t["fabrication_vetoed"]]

    out_skill = {
        "skill": skill,
        **({"archetype": arch} if arch != "bullet" else {}),
        "mode": mode,
        "backend": backend.name,
        "model": getattr(backend, "model", None) or backend.name,
        "synthetic": backend.synthetic,
        "split": split,
        "seeds": seeds,
        "included_criteria": [c["key"] for c in criteria_to_judge],
        "skill_doc_sha256": skill_sha,
        "tasks": per_task,
        "mean_score": round(st.mean(scores), 2) if scores else 0.0,
        "min_score": min(scores) if scores else 0.0,
        "max_score": max(scores) if scores else 0.0,
        "stdev": round(st.pstdev(scores), 2) if len(scores) > 1 else 0.0,
        "any_fabrication": any(t["fabrication_vetoed"] for t in per_task),
        "unstable": any(t["unstable_criteria"] for t in per_task),
        "unvetoed_mean_score": round(st.mean([t["score"] for t in unvetoed]), 2)
        if unvetoed
        else None,
        "unvetoed_tasks": len(unvetoed),
    }
    if grader is not backend:
        out_skill["judge_model"] = getattr(grader, "model", None) or grader.name
    return out_skill


def rubric_fingerprint(rubric: dict) -> str:
    """Identify the exact rubric a report was scored against.

    A report that does not record its rubric cannot be compared against one
    produced under a different rubric. That failure is silent: the inter-judge
    tool re-judges with the current anchors and reads the primary scores out of
    a report generated under older ones, then reports the difference between
    fresh numbers and stale ones as a disagreement between judges.
    """
    payload = json.dumps(
        {c["key"]: c["anchors"] for c in rubric["criteria"]
         if c.get("enabled", True) and c["weight"] > 0},
        sort_keys=True,
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def scoring_fingerprint() -> str:
    """Identify the exact scoring policy a report's numbers were produced under.

    `rubric_fingerprint` hashes the anchors, so it is blind to every change to
    the functions that turn an anchor score into a reported number. The
    placeholder caps are exactly such a change: they landed with the anchors
    untouched, and `layer3_interjudge.py` therefore compared a pre-cap report
    against a post-cap run, completed a full 30-call comparison and exited 0
    where it should have refused. The report really was stale, and the guard
    could not see it.

    The function bodies are read from the source rather than restated here, so
    a branch or a constant added to one of them cannot be forgotten in this
    list and silently reopen the same hole. The module-level patterns and
    constants they close over are hashed alongside, because changing a regex is
    exactly as behavioural as changing a body.
    """
    functions = (classify_placeholders, worst_case_placeholders,
                 apply_placeholder_cap)
    constants = [
        PLACEHOLDER_RE.pattern,
        _FORMULA_VARIABLE_RE.pattern,
        _MEASURED_BY_RE.pattern,
        repr(PLACEHOLDER_CAP),
        repr(sorted(_INSTRUCTION_VERBS)),
        repr(_WRITER_MARKER),
        repr(_HEAD_PUNCTUATION),
    ]
    payload = "".join(inspect.getsource(fn) for fn in functions) + "".join(constants)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def _prompt_contract_hash() -> str:
    payload = "".join(
        inspect.getsource(fn)
        for fn in (build_prompt, OpenAICompatibleBackend.generate, OpenAICompatibleBackend.judge)
    ) + json.dumps(GENERATION_PROMPTS, sort_keys=True)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def _effective_rubric_hash(rubric: dict, *, include_disabled: bool) -> str:
    payload = json.dumps(
        [
            {
                "key": c.get("key"),
                "label": c.get("label"),
                "weight": c.get("weight"),
                "enabled": c.get("enabled", True),
                "anchors": c.get("anchors"),
            }
            for c in rubric["criteria"]
            if include_disabled or c.get("enabled", True)
        ],
        sort_keys=True,
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def suite_rubric_fingerprint(
    spec: dict,
    selected_skills: list[str] | None = None,
    *,
    include_disabled: bool = False,
) -> str:
    """Compute deterministic rubric fingerprint across single- or multi-rubric suites."""
    skills = list(selected_skills) if selected_skills is not None else list(spec["skills"].keys())
    resolved = {s: resolve_skill_rubric(spec["skills"][s], spec) for s in skills}
    root_rubric = spec.get("rubric")
    if isinstance(root_rubric, dict) and skills and all(r == root_rubric for r in resolved.values()):
        return (
            _effective_rubric_hash(root_rubric, include_disabled=True)
            if include_disabled
            else rubric_fingerprint(root_rubric)
        )

    per_skill: dict[str, object] = {}
    for skill in sorted(skills):
        rubric = resolved[skill]
        if include_disabled:
            per_skill[skill] = [
                {
                    "key": c.get("key"),
                    "label": c.get("label"),
                    "weight": c.get("weight"),
                    "enabled": c.get("enabled", True),
                    "anchors": c.get("anchors"),
                }
                for c in rubric["criteria"]
            ]
        else:
            per_skill[skill] = {
                c["key"]: {
                    "label": c.get("label"),
                    "weight": c["weight"],
                    "anchors": c["anchors"],
                }
                for c in rubric["criteria"]
                if c.get("enabled", True) and c["weight"] > 0
            }
    return hashlib.sha256(json.dumps(per_skill, sort_keys=True).encode("utf-8")).hexdigest()[:16]


def _effective_suite_rubric_hash(
    spec: dict,
    selected_skills: list[str],
    *,
    include_disabled: bool,
) -> str:
    resolved = {s: resolve_skill_rubric(spec["skills"][s], spec) for s in selected_skills}
    root_rubric = spec.get("rubric")
    if isinstance(root_rubric, dict) and selected_skills and all(r == root_rubric for r in resolved.values()):
        return _effective_rubric_hash(root_rubric, include_disabled=include_disabled)

    per_skill = {
        skill: [
            {
                "key": c.get("key"),
                "label": c.get("label"),
                "weight": c.get("weight"),
                "enabled": c.get("enabled", True),
                "anchors": c.get("anchors"),
            }
            for c in resolved[skill]["criteria"]
            if include_disabled or c.get("enabled", True)
        ]
        for skill in sorted(selected_skills)
    }
    return hashlib.sha256(json.dumps(per_skill, sort_keys=True).encode("utf-8")).hexdigest()[:16]


def task_set_fingerprint(spec: dict, selected_skills: list[str]) -> str:
    """Compute a deterministic hash covering task prompts and expectations for selected_skills."""
    return hashlib.sha256(
        json.dumps(
            {s: spec["skills"][s] for s in selected_skills},
            sort_keys=True,
        ).encode("utf-8")
    ).hexdigest()[:16]


def _eval_contract_hash(*, include_domains: bool = True) -> str:
    payload = "".join(
        inspect.getsource(fn)
        for fn in (
            mechanical_evidence,
            OpenAICompatibleBackend._chat,
            build_prompt,
        )
    ) + json.dumps([FILLER, PASSIVE_MARKERS, PLACEHOLDER_RE.pattern])
    if include_domains:
        payload += domain_contract_fingerprint()
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def _atomic_write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(payload, indent=2)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_name, path)
    except Exception:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


def main() -> int:
    configure_utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--backend", default="stub",
                    help="'stub' (offline, synthetic) or 'openai_compatible' (live)")
    ap.add_argument("--mode", default="skill", choices=["skill", "baseline"],
                    help="'skill' (inject SKILL.md) or 'baseline' (raw prompt without SKILL.md)")
    ap.add_argument("--suite", default="bullet", choices=["bullet", "catalog", "all"],
                    help="'bullet' (3 Gate G1 skills), 'catalog' (30 expansion skills), or 'all' (all 33 skills)")
    ap.add_argument("--tasks", type=Path, default=None,
                    help="explicit task spec JSON path (overrides --suite file selection)")
    ap.add_argument("--archetype", default=None, choices=[*ARCHETYPES, "bullet"],
                    help="filter skills by output archetype")
    ap.add_argument("--skills", nargs="+", default=None,
                    help="evaluate only the named skill slug(s)")
    ap.add_argument("--include-disabled", action="store_true",
                    help="also judge criteria with enabled=false (e.g. craft)")
    ap.add_argument("--split", default="held_out", choices=["held_out", "train", "all"])
    ap.add_argument("--seeds", type=int, default=3)
    ap.add_argument("--judge-temperature", type=float, default=0.0,
                    help="Sampling temperature for the judge. 0.0 (default) makes "
                         "--seeds a reproducibility check -- same input, same score, "
                         "which is what a regression gate needs. Raise it above 0 to "
                         "make --seeds a sampling-variance measurement instead.")
    ap.add_argument("--min-score", type=float, default=None,
                    help="fail if any skill scores below this (live backends only)")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--resume", type=Path, default=None,
                    help="checkpoint file to resume from / write atomically per task")
    ap.add_argument("--judge-base-url", default=None,
                    help="optional separate OpenAI-compatible base URL for rubric judging")
    ap.add_argument("--judge-api-key", default=None,
                    help="optional separate API key for rubric judging")
    ap.add_argument("--judge-model", default=None,
                    help="optional separate model for rubric judging (splits generator/judge quotas)")
    ap.add_argument("--judge-delay", type=float, default=None,
                    help="optional per-call delay (seconds) for the split judge backend")
    ap.add_argument("--json", type=Path, default=None)
    args = ap.parse_args()

    if args.seeds < 1:
        print("--seeds must be at least 1", file=sys.stderr)
        return 2

    try:
        spec = load_task_spec(suite=args.suite, tasks_path=args.tasks)
    except (ValueError, OSError, json.JSONDecodeError) as exc:
        print(f"FATAL: cannot load task spec: {exc}", file=sys.stderr)
        return 2

    selected_skills = list(spec["skills"].keys())
    if args.archetype is not None:
        selected_skills = [
            s for s in selected_skills
            if (spec["skills"][s].get("archetype") or "bullet") == args.archetype
        ]
        if not selected_skills:
            print(
                f"no skills match --archetype {args.archetype!r} in suite {args.suite!r}",
                file=sys.stderr,
            )
            return 2

    if args.skills:
        seen_skills: set[str] = set()
        dup_skills = [s for s in args.skills if s in seen_skills or seen_skills.add(s)]
        if dup_skills:
            print(
                f"duplicate skill(s) not allowed in --skills: {dup_skills}",
                file=sys.stderr,
            )
            return 2
        unknown = [s for s in args.skills if s not in spec["skills"]]
        if unknown:
            print(
                f"unknown skill(s): {unknown}; available: {sorted(spec['skills'].keys())}",
                file=sys.stderr,
            )
            return 2
        if args.archetype is not None:
            conflicting = [
                s for s in args.skills
                if (spec["skills"][s].get("archetype") or "bullet") != args.archetype
            ]
            if conflicting:
                print(
                    f"skill(s) {conflicting} do not match --archetype {args.archetype!r}",
                    file=sys.stderr,
                )
                return 2
        selected_skills = args.skills

    if args.list:
        for skill in selected_skills:
            data = spec["skills"][skill]
            counts: dict[str, int] = {}
            for t in data["tasks"]:
                counts[t["split"]] = counts.get(t["split"], 0) + 1
            arch_tag = data.get("archetype")
            suffix = f"  [{arch_tag}]" if arch_tag else ""
            print(f"{skill:<28}{counts}{suffix}")
        return 0

    try:
        backend = build_backend(args.backend, args.judge_temperature)
        judge_backend = build_judge_backend(
            args.backend,
            args.judge_temperature,
            backend,
            judge_base_url=args.judge_base_url,
            judge_api_key=args.judge_api_key,
            judge_model=args.judge_model,
            judge_delay=args.judge_delay,
        )
    except BackendUnavailable as exc:
        print(f"FATAL: {exc}", file=sys.stderr)
        return 1

    skill_rubrics = {
        skill: resolve_skill_rubric(spec["skills"][skill], spec)
        for skill in selected_skills
    }
    included_criteria: list[str] = []
    seen_criteria: set[str] = set()
    for skill in selected_skills:
        for c in skill_rubrics[skill]["criteria"]:
            if (args.include_disabled or c.get("enabled", True)) and c["key"] not in seen_criteria:
                seen_criteria.add(c["key"])
                included_criteria.append(c["key"])
    rubric_fp = suite_rubric_fingerprint(spec, selected_skills)
    effective_rubric_fp = _effective_suite_rubric_hash(
        spec, selected_skills, include_disabled=args.include_disabled
    )
    model_name = getattr(backend, "model", None) or backend.name
    judge_model_name = getattr(judge_backend, "model", None) or judge_backend.name
    skill_docs = {
        skill: ("" if args.mode == "baseline" else read_skill_doc(skill))
        for skill in selected_skills
    }
    skill_hashes = {
        skill: (
            None
            if args.mode == "baseline"
            else hashlib.sha256(skill_docs[skill].encode("utf-8")).hexdigest()[:16]
        )
        for skill in selected_skills
    }
    task_set_hash = task_set_fingerprint(spec, selected_skills)
    include_domains = (
        args.suite != "bullet"
        or args.tasks is not None
        or any((spec["skills"][s].get("archetype") or "bullet") != "bullet" for s in selected_skills)
    )
    eval_contract_hash = _eval_contract_hash(include_domains=include_domains)
    provenance = {
        "suite": args.suite,
        "mode": args.mode,
        "backend": backend.name,
        "model": model_name,
        "endpoint": getattr(backend, "base", None),
        "judge_temperature": args.judge_temperature,
        "split": args.split,
        "seeds": args.seeds,
        "include_disabled": args.include_disabled,
        "skills": selected_skills,
        "rubric_fingerprint": rubric_fp,
        "effective_rubric_sha256": effective_rubric_fp,
        "scoring_fingerprint": scoring_fingerprint(),
        "eval_contract_sha256": eval_contract_hash,
        "task_set_sha256": task_set_hash,
        "skill_doc_sha256": skill_hashes,
        "prompt_hash": _prompt_contract_hash(),
    }
    if judge_backend is not backend:
        provenance["judge_model"] = judge_model_name
        provenance["judge_endpoint"] = getattr(judge_backend, "base", None)

    cached_by_skill: dict[str, dict[str, dict]] = {}
    if args.resume is not None and args.resume.exists():
        try:
            ckpt = json.loads(args.resume.read_text(encoding="utf-8"))
        except Exception as exc:
            print(
                f"FATAL: checkpoint {args.resume} is unreadable/corrupted JSON ({exc}); "
                "delete or repair it before resuming.",
                file=sys.stderr,
            )
            return 2
        if not isinstance(ckpt, dict) or ckpt.get("provenance") != provenance:
            recorded = (ckpt or {}).get("provenance", {}) if isinstance(ckpt, dict) else {}
            diffs = [
                k for k in sorted(set(provenance) | set(recorded))
                if provenance.get(k) != recorded.get(k)
            ]
            print(
                f"FATAL: checkpoint {args.resume} provenance mismatch on {diffs}; "
                "refusing to mix cached and fresh results. Use a fresh --resume file or remove the stale checkpoint.",
                file=sys.stderr,
            )
            return 2
        cached_by_skill = {
            s: dict(tmap) for s, tmap in (ckpt.get("tasks_by_skill") or {}).items()
        }

    def _save_ckpt(skill_name: str, task_record: dict) -> None:
        if args.resume is None:
            return
        cached_by_skill.setdefault(skill_name, {})[task_record["id"]] = task_record
        _atomic_write_json(
            args.resume,
            {"provenance": provenance, "tasks_by_skill": cached_by_skill},
        )

    try:
        results = [
            evaluate_skill(
                skill,
                spec["skills"][skill],
                skill_rubrics[skill],
                backend,
                args.split,
                args.seeds,
                include_disabled=args.include_disabled,
                mode=args.mode,
                cached_tasks=cached_by_skill.get(skill),
                on_task_done=_save_ckpt if args.resume is not None else None,
                judge_backend=judge_backend,
                skill_doc_override=skill_docs[skill],
            )
            for skill in selected_skills
        ]
    except BackendUnavailable as exc:
        print(f"FATAL: {exc}", file=sys.stderr)
        return 1

    print("=" * 76)
    print("   VAELOOM SKILL JUDGING  (Layer 3: rubric-anchored)")
    print("=" * 76)
    print(f"backend   : {backend.name} ({model_name})")
    if judge_backend is not backend:
        print(f"judge     : {judge_backend.name} ({judge_model_name})")
    if args.suite != "bullet" or args.tasks is not None:
        print(f"suite     : {args.suite}")
    print(f"mode      : {args.mode}")
    print(f"split     : {args.split}")
    print(f"seeds     : {args.seeds}")
    print(f"criteria  : {', '.join(included_criteria)}")
    if args.judge_temperature == 0.0 and args.seeds > 1:
        print("            -> reproducibility mode (temperature 0.0): these seeds")
        print("               confirm the same input yields the same score. This is")
        print("               NOT sampling variance -- use --judge-temperature > 0")
        print("               for that.")
    if backend.synthetic:
        print("SYNTHETIC : TRUE -- deterministic stand-in, NOT a model. No quality")
        print("            verdict is available from this run. See below.")
    print("=" * 76)

    # The criterion rows print two different numbers whenever a placeholder cap
    # fired, and only one of them is in the task score. Without a legend a reader
    # adds the column up, does not get the score beside it, and concludes the
    # arithmetic is broken.
    print("legend    : a criterion prints judge->capped when a placeholder cap")
    print("            was applied to it; the arrow's right side is what the task")
    print("            score is computed from. No arrow means no cap.")
    print("=" * 76)

    for r in results:
        print(f"\n{r['skill']}  mean={r['mean_score']}/10  "
              f"(min {r['min_score']}, max {r['max_score']}, sd {r['stdev']})")
        for t in r["tasks"]:
            flag = " FABRICATION-VETOED" if t["fabrication_vetoed"] else ""
            unstable = f"  unstable={t['unstable_criteria']}" if t["unstable_criteria"] else ""
            print(f"  {t['id']:<20} score={t['score']:<6}{flag}{unstable}")
            for key, c in t["criteria"].items():
                mark = "!" if c["unstable"] else " "
                weight = f"w={c['weight']:<6}" if c["weight"] > 0 else "DISABLED "
                # Both numbers, labelled by an arrow, because the capped one is
                # the one the score above was computed from and printing only
                # the raw mean would leave the column not adding up to it.
                capped = c.get("mean_capped", c["mean"])
                judged = (f"{c['mean']:>4}->{capped:<4}" if capped != c["mean"]
                          else f"{c['mean']:>5}     ")
                print(f"    {mark}{key:<14}{judged}/10  {weight}samples={c['samples']} sd={c['stdev']}")

    # Surfaced automatically so a criterion that has stopped measuring anything
    # is reported rather than quietly subtracted from every score.
    flat = non_discriminating(results)
    if flat:
        print("\nNON-DISCRIMINATING CRITERIA (constant across every task judged):")
        for key, values in sorted(flat.items()):
            weighted = any(
                c["key"] == key and c["weight"] > 0
                for rubric in skill_rubrics.values()
                for c in rubric["criteria"]
            )
            state = "STILL WEIGHTED - its score is meaningless" if weighted else "already disabled (excluded from the mean)"
            print(f"  {key:<14} returned only {sorted(values)} across "
                  f"{sum(len(r['tasks']) for r in results)} task(s) -- {state}")

    print("\n" + "-" * 76)
    if backend.synthetic:
        print("PLUMBING REPORT (synthetic backend -- NOT a quality measurement)")
        print("  The harness executed, splits were disjoint, scoring aggregated and")
        print("  variance was computed. None of that says anything about the skills.")
        print("  For a real number, select a live backend and provide credentials.")
        print("-" * 76)
        if args.json:
            _atomic_write_json(
                args.json,
                {
                    "synthetic": True,
                    **({"suite": args.suite} if args.suite != "bullet" or args.tasks is not None else {}),
                    "backend": backend.name,
                    "model": model_name,
                    "mode": args.mode,
                    "included_criteria": included_criteria,
                    "rubric_fingerprint": rubric_fp,
                    "scoring_fingerprint": scoring_fingerprint(),
                    **({"include_disabled": args.include_disabled} if include_domains else {}),
                    **({"effective_rubric_sha256": effective_rubric_fp} if include_domains else {}),
                    **({"eval_contract_sha256": eval_contract_hash} if include_domains else {}),
                    "task_set_sha256": task_set_hash,
                    "skill_doc_sha256": skill_hashes,
                    "prompt_hash": _prompt_contract_hash(),
                    "judge_temperature": args.judge_temperature,
                    "results": results,
                },
            )
            print(f"report written to {args.json}")
        return 0

    print("QUALITY REPORT (live backend)")

    # The fabrication rate is reported ahead of the rubric means because when it
    # is high it dominates them: a vetoed task is pinned to 0 regardless of how
    # well it scored on the rubric. Quoting the mean alone would hide that.
    total_tasks = sum(len(r["tasks"]) for r in results)
    vetoed = sum(1 for r in results for t in r["tasks"] if t["fabrication_vetoed"])
    rate = (100.0 * vetoed / total_tasks) if total_tasks else 0.0
    print(f"\n  FABRICATION RATE : {vetoed}/{total_tasks} tasks ({rate:.0f}%)")
    print("    This is the load-bearing result. Any task that invents a figure not")
    print("    present in its source is pinned to 0 by the mechanical veto, so a")
    print("    high rate compresses the rubric means downward and makes them")
    print("    uninformative on their own. Fix fabrication first, then read means.")
    print()

    # Vetoed work is excluded from this mean rather than counted as a zero, so
    # that "writes well" and "invents numbers" stay separable. On the live run
    # the two skills scored 5.34 and 3.48 overall but 7.13 and 6.96 on unvetoed
    # work -- the headline was measuring fabrication, not writing.
    print(f"  {'skill':<26}{'overall':>9}{'unvetoed':>10}{'n':>4}   reading")
    print("  " + "-" * 70)
    for r in results:
        if r["unvetoed_tasks"]:
            unvetoed_mean = r["unvetoed_mean_score"]
            gap = round(r["mean_score"] - unvetoed_mean, 2)
            reading = (
                f"writing is fine; the loss is fabrication ({gap:+.2f})"
                if abs(gap) >= 1.0
                else "consistent across both views"
            )
            print(f"  {r['skill']:<26}{r['mean_score']:>9}{unvetoed_mean:>10}"
                  f"{r['unvetoed_tasks']:>4}   {reading}")
        else:
            print(f"  {r['skill']:<26}{r['mean_score']:>9}{'n/a':>10}{0:>4}   every task vetoed")
    print()
    print("    overall includes vetoed tasks as zeros; unvetoed excludes them.")
    print("    A large gap means the skill is not bad at the writing, it is bad at")
    print("    not inventing numbers -- a different and more fixable defect.")
    print()
    for r in results:
        if r["any_fabrication"]:
            print(f"  {r['skill']}: FABRICATION observed -- mechanical veto applied")
        if r["unstable"]:
            print(f"  {r['skill']}: criterion seeds disagreed; treat the mean as unreliable")
    if vetoed == total_tasks and total_tasks:
        print("  NOTE: every task was vetoed, so the rubric contributed nothing to")
        print("        this run's scores. This measures fabrication, not writing skill.")
    print("-" * 76)

    if args.json:
        _atomic_write_json(
            args.json,
            {
                "synthetic": False,
                **({"suite": args.suite} if args.suite != "bullet" or args.tasks is not None else {}),
                "backend": backend.name,
                "model": model_name,
                "mode": args.mode,
                "included_criteria": included_criteria,
                "rubric_fingerprint": rubric_fp,
                "scoring_fingerprint": scoring_fingerprint(),
                **({"include_disabled": args.include_disabled} if include_domains else {}),
                **({"effective_rubric_sha256": effective_rubric_fp} if include_domains else {}),
                **({"eval_contract_sha256": eval_contract_hash} if include_domains else {}),
                "task_set_sha256": task_set_hash,
                "skill_doc_sha256": skill_hashes,
                "prompt_hash": _prompt_contract_hash(),
                "judge_temperature": args.judge_temperature,
                "fabrication": {
                    "vetoed_tasks": vetoed,
                    "total_tasks": total_tasks,
                    "rate_pct": round(rate, 1),
                    "primary_metric": True,
                },
                "results": results,
                **({"judge_model": judge_model_name} if judge_backend is not backend else {}),
            },
        )
        print(f"report written to {args.json}")

    if args.min_score is not None:
        below = [r for r in results if r["mean_score"] < args.min_score]
        if below:
            print(f"\nFAIL: below the {args.min_score}/10 floor:")
            for r in below:
                print(f"  {r['skill']:<28}{r['mean_score']}")
            return 1
        print(f"\nPASS: every judged skill is at or above {args.min_score}/10")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())