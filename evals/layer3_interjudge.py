"""Inter-judge calibration: judge the same candidates with a second model family.

Self-agreement at temperature 0.0 is trivially perfect and says nothing about
whether the rubric is right. Two judges from different families agreeing is
evidence the anchors describe something real; two judges diverging localises
exactly which criterion is ambiguous.

No generation happens here. The candidates come from a committed live report, so
this measures the rubric rather than the generator, and costs one judging call
per criterion-task pair.

Credentials come from the API app's .env (LLM_PROVIDER=groq, LLM_API_KEY,
LLM_MODEL) -- the same miss as the Layer 3 live run, where an earlier check that
read only process env vars concluded no keys existed.

Run:  python evals/layer3_interjudge.py [--report layer3-live-s3.json]
Exit: 0 on a completed comparison, 2 when the report cannot be compared
against the current rubric or scoring policy. It does not gate on agreement --
a rubric two judges disagree about is a finding to act on, not a build failure.
"""
from __future__ import annotations

import argparse
import hashlib
import http.client
import inspect
import json
import statistics as st
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "evals") not in sys.path:
    sys.path.insert(0, str(ROOT / "evals"))
from evals.env_config import configure_utf8_stdio, resolve_env  # noqa: E402
from evals.layer3_judge import (  # noqa: E402
    _effective_rubric_hash,
    _extract_json_dict,
    apply_placeholder_cap,
    build_prompt,
    classify_placeholders,
    load_task_spec,
    mechanical_evidence,
    resolve_skill_rubric,
    suite_rubric_fingerprint,
    task_set_fingerprint,
)

DEFAULT_SECOND_BASE_URL = "https://api.groq.com/openai/v1"
DEFAULT_SECOND_MODEL = "openai/gpt-oss-120b"

GRADING_INSTRUCTIONS = (
    "You are a strict rubric grader. Reply with JSON only: "
    '{"score": <int 0-10>, "rationale": "<one sentence>"}. '
    "Use only the rubric anchors provided. Do not reward length."
)


def load_env(
    *,
    second_model: str | None = None,
    second_base_url: str | None = None,
) -> dict[str, str]:
    """Resolve second-judge credentials with strict precedence:
    CLI flag > SECOND_JUDGE_* env > legacy LLM_* env > ./.env (if not disabled).
    Never reads sibling directories outside this repository.
    """
    env = resolve_env((
        "SECOND_JUDGE_BASE_URL",
        "SECOND_JUDGE_API_KEY",
        "SECOND_JUDGE_MODEL",
        "LLM_BASE_URL",
        "LLM_API_KEY",
        "LLM_MODEL",
    ))
    api_key = env.get("SECOND_JUDGE_API_KEY") or env.get("LLM_API_KEY") or ""
    model = second_model or env.get("SECOND_JUDGE_MODEL") or env.get("LLM_MODEL") or DEFAULT_SECOND_MODEL
    base_url = (
        second_base_url
        or env.get("SECOND_JUDGE_BASE_URL")
        or env.get("LLM_BASE_URL")
        or DEFAULT_SECOND_BASE_URL
    )
    if not api_key:
        raise SystemExit(
            "FATAL: no SECOND_JUDGE_API_KEY (or LLM_API_KEY) configured via environment or ./.env. "
            "See .env.example. Refusing to run without credentials rather than report a made-up number."
        )
    return {
        "api_key": api_key,
        "model": model,
        "base_url": base_url.rstrip("/"),
    }


class SecondJudge:
    RETRYABLE_HTTP = frozenset({429, 500, 502, 503, 504})

    def __init__(self, model: str, base_url: str, api_key: str) -> None:
        self.model = model
        self.base = base_url.rstrip("/")
        self.key = api_key
        self.calls = 0

    def score(
        self,
        criterion: dict,
        task: dict,
        candidate: str,
        *,
        archetype: str | None = None,
    ) -> int:
        ev = mechanical_evidence(
            candidate,
            task.get("mechanical_expectations", {}),
            source_input=task.get("input", ""),
            archetype=archetype,
        )
        prompt = build_prompt(task, criterion, ev, candidate)
        body = json.dumps({
            "model": self.model,
            # Some endpoints reject a separate "system" role, so prepend cleanly.
            "messages": [{"role": "user", "content": GRADING_INSTRUCTIONS + "\n\n" + prompt}],
            "temperature": 0.0,
        }).encode("utf-8")

        max_attempts = 6
        raw = ""
        for attempt in range(max_attempts):
            req = urllib.request.Request(
                f"{self.base}/chat/completions",
                data=body,
                headers={
                    "Content-Type": "application/json",
                    "User-Agent": "curl/8.0",
                    "Authorization": f"Bearer {self.key}",
                },
            )
            try:
                with urllib.request.urlopen(req, timeout=90) as resp:
                    raw = resp.read().decode("utf-8", errors="replace")
                self.calls += 1
                break
            except urllib.error.HTTPError as exc:
                err_body = ""
                if hasattr(exc, "read"):
                    try:
                        err_body = exc.read().decode("utf-8", errors="replace")[:200]
                    except Exception:
                        err_body = ""
                if exc.code in self.RETRYABLE_HTTP and attempt + 1 < max_attempts:
                    hdrs = getattr(exc, "headers", None)
                    ra = hdrs.get("Retry-After") if hdrs else None
                    try:
                        delay = min(max(float(ra), 0.1), 60.0) if ra is not None else float(12 * (attempt + 1))
                    except (TypeError, ValueError):
                        delay = float(12 * (attempt + 1))
                    time.sleep(delay)
                    continue
                raise SystemExit(
                    f"FATAL: second judge returned HTTP {exc.code} after {attempt} retries: {err_body}"
                ) from None
            except (urllib.error.URLError, TimeoutError, http.client.HTTPException, OSError) as exc:
                if attempt + 1 < max_attempts:
                    time.sleep(float(12 * (attempt + 1)))
                    continue
                reason = getattr(exc, "reason", str(exc))
                raise SystemExit(
                    f"FATAL: second judge network error after {attempt} retries: {reason}"
                ) from None

        try:
            payload = json.loads(raw)
            content = ((payload.get("choices") or [{}])[0].get("message") or {}).get("content")
        except (ValueError, IndexError, TypeError) as exc:
            raise SystemExit(f"FATAL: malformed second judge payload: {exc}") from None
        if not isinstance(content, str) or not content.strip():
            raise SystemExit("FATAL: second judge returned empty or missing message content")

        parsed = _extract_json_dict(content)
        if not parsed:
            raise SystemExit(f"FATAL: second judge returned no JSON: {content[:200]}")
        raw_score = parsed.get("score")
        if isinstance(raw_score, bool) or not isinstance(raw_score, (int, float)):
            raise SystemExit(f"FATAL: second judge returned non-numeric score: {raw_score!r}")
        return max(0, min(10, int(round(float(raw_score)))))


def provenance_problem(
    report: dict,
    rubric_or_spec: dict,
    report_name: str,
    *,
    selected_skills: list[str] | None = None,
    require_task_set_sha256: bool = False,
    require_eval_contract_sha256: bool = False,
) -> str | None:
    """Why this report may not be compared against a fresh judgement, or None.

    Two independent questions, and they fail independently.

    **Rubric.** A report produced under different anchors cannot be compared
    against one judged with the current ones: the tool would measure the rubric
    change and report it as judge disagreement. That mistake cost one wasted
    measurement here before this check existed.

    **Scoring.** A report produced under different scoring *functions* has the
    same problem one level down, and the rubric check cannot see it -- the caps
    landed with the anchors untouched, so the two fingerprints that matter
    disagree while the one being checked matches. Running this check before the
    caps existed cost a full 30-call comparison and an exit 0 where the honest
    answer was exit 2.

    Returns the reason rather than raising, so the caller prints it once and
    exits 2. A test can therefore ask whether a report would be accepted
    without credentials and without spending a call, which is the only way to
    test the accept case at all.
    """
    from evals.layer3_judge import (
        _effective_suite_rubric_hash,
        _eval_contract_hash,
        rubric_fingerprint,
        scoring_fingerprint,
    )

    skills_in_spec: list[str] | None = None
    if "skills" in rubric_or_spec:
        if selected_skills is not None:
            skills = selected_skills
        else:
            report_skills = [r["skill"] for r in report.get("results", []) if "skill" in r]
            skills = report_skills if report_skills else list(rubric_or_spec["skills"].keys())
        unknown = [s for s in skills if s not in rubric_or_spec["skills"]]
        if unknown:
            return (
                f"{report_name} contains skill(s) {unknown} not present in the loaded task spec; "
                "pass matching --suite ('bullet', 'catalog', or 'all') or --tasks."
            )
        for skill_name in skills:
            seen_tids: set[str] = set()
            for task in rubric_or_spec["skills"][skill_name].get("tasks", []):
                tid = task.get("id") if isinstance(task, dict) else None
                if not isinstance(tid, str) or not tid:
                    return f"loaded task spec has task missing non-empty ID in skill {skill_name!r}."
                if tid in seen_tids:
                    return f"loaded task spec contains duplicate task ID {tid!r} in skill {skill_name!r}."
                seen_tids.add(tid)
        missing_task_ids: list[str] = []
        for result in report.get("results", []):
            skill_name = result.get("skill")
            if skill_name not in rubric_or_spec["skills"]:
                continue
            valid_ids = {t["id"] for t in rubric_or_spec["skills"][skill_name].get("tasks", [])}
            for task_entry in result.get("tasks", []):
                tid = task_entry.get("id")
                if tid not in valid_ids:
                    missing_task_ids.append(f"{skill_name}:{tid}")
        if missing_task_ids:
            return (
                f"{report_name} references unknown task ID(s) {missing_task_ids} missing from the "
                "loaded task spec; pass matching --suite or --tasks."
            )
        skills_in_spec = skills
        current = suite_rubric_fingerprint(rubric_or_spec, skills)
    else:
        current = rubric_fingerprint(rubric_or_spec)
    recorded = report.get("rubric_fingerprint")
    if recorded is None:
        return (f"{report_name} records no rubric_fingerprint, so it "
                "cannot be shown to have been scored against the current anchors.\n"
                "       Re-generate it:\n"
                "         python evals/layer3_judge.py --backend openai_compatible "
                "--split all --seeds 3 --json <report>")
    if recorded != current:
        return (f"{report_name} was scored against rubric "
                f"{recorded}, but the current rubric is {current}.\n"
                "       Comparing them would measure the rubric change, not "
                "judge agreement. Re-generate the report first.")

    current_scoring = scoring_fingerprint()
    recorded_scoring = report.get("scoring_fingerprint")
    if recorded_scoring is None:
        return (f"{report_name} records no scoring_fingerprint, so it cannot be "
                "shown to have been scored under the current placeholder caps. "
                "Matching anchors are not sufficient: the cap and "
                "classification functions are what turn them into numbers.\n"
                "       Re-generate it:\n"
                "         python evals/layer3_judge.py --backend openai_compatible "
                "--split all --seeds 3 --json <report>")
    if recorded_scoring != current_scoring:
        return (f"{report_name} was scored under scoring policy "
                f"{recorded_scoring}, but the current one is {current_scoring}.\n"
                "       The anchors are the same, so the rubric fingerprint "
                "matches; what moved is the code that caps and classifies. "
                "Comparing them would measure the policy change, not judge "
                "agreement. Re-generate the report first.")

    if skills_in_spec is not None:
        suite_val = report.get("suite")
        require_task_hash = require_task_set_sha256 or suite_val in {"catalog", "all"}
        recorded_task_set = report.get("task_set_sha256")
        if recorded_task_set is None:
            if require_task_hash:
                return (
                    f"{report_name} records no task_set_sha256, so its source prompts and "
                    "expectations cannot be verified against the loaded task spec."
                )
        else:
            current_task_set = task_set_fingerprint(rubric_or_spec, skills_in_spec)
            if recorded_task_set != current_task_set:
                ids_by_skill = {
                    r["skill"]: {
                        t.get("id") for t in r.get("tasks", [])
                    }
                    for r in report.get("results", [])
                    if isinstance(r, dict) and "skill" in r
                }
                judged_subset = {
                    s: {
                        "tasks": [
                            t for t in rubric_or_spec["skills"][s].get("tasks", [])
                            if t.get("id") in ids_by_skill.get(s, set())
                        ]
                    }
                    for s in skills_in_spec
                }
                judged_subset_hash = hashlib.sha256(
                    json.dumps(judged_subset, sort_keys=True).encode("utf-8")
                ).hexdigest()[:16]
                legacy_g1_ok = (
                    not require_task_hash
                    and suite_val in (None, "bullet")
                    and recorded_task_set == "0b5fbac6e61c3f6c"
                    and set(skills_in_spec) == {"resume-bullet-writer", "resume-quantifier"}
                    and judged_subset_hash == "c825fb1d06500edb"
                )
                if not legacy_g1_ok:
                    return (
                        f"{report_name} was generated against task set {recorded_task_set}, "
                        f"but the loaded task spec computes {current_task_set}.\n"
                        "       Comparing against changed task inputs/expectations would measure "
                        "task drift rather than judge agreement. Re-generate or pass matching --tasks."
                    )

        has_recorded_eff_rubric = "effective_rubric_sha256" in report
        enforce_eff_rubric = (
            require_eval_contract_sha256
            or suite_val in {"catalog", "all"}
            or has_recorded_eff_rubric
        )
        if enforce_eff_rubric:
            recorded_eff_rubric = report.get("effective_rubric_sha256")
            if isinstance(report.get("include_disabled"), bool):
                include_disabled = report["include_disabled"]
            else:
                include_disabled = False
                for r in report.get("results", []):
                    if not isinstance(r, dict):
                        continue
                    r_skill = r.get("skill")
                    if r_skill not in rubric_or_spec["skills"]:
                        continue
                    skill_disabled_keys = {
                        c["key"]
                        for c in resolve_skill_rubric(
                            rubric_or_spec["skills"][r_skill], rubric_or_spec
                        )["criteria"]
                        if not c.get("enabled", True)
                    }
                    if not skill_disabled_keys:
                        continue
                    skill_recorded_keys = set(r.get("included_criteria", []))
                    for t in r.get("tasks", []):
                        if isinstance(t, dict) and isinstance(t.get("criteria"), dict):
                            skill_recorded_keys.update(t["criteria"].keys())
                    if skill_recorded_keys & skill_disabled_keys:
                        include_disabled = True
                        break
            current_eff_rubric = _effective_suite_rubric_hash(
                rubric_or_spec,
                skills_in_spec,
                include_disabled=include_disabled,
            )
            if recorded_eff_rubric is None:
                return (
                    f"{report_name} records no effective_rubric_sha256, so prompt-visible "
                    "criterion labels and enabled state cannot be verified against the loaded spec."
                )
            if recorded_eff_rubric != current_eff_rubric:
                return (
                    f"{report_name} records effective rubric {recorded_eff_rubric}, "
                    f"but the loaded spec computes {current_eff_rubric} (label, weight, enabled, or anchor changed)."
                )

        has_recorded_eval_contract = "eval_contract_sha256" in report
        include_domains = (
            require_eval_contract_sha256
            or suite_val in {"catalog", "all"}
            or has_recorded_eval_contract
            or any(
                (rubric_or_spec["skills"][s].get("archetype") or "bullet") != "bullet"
                for s in skills_in_spec
            )
        )
        enforce_eval_contract = (
            require_eval_contract_sha256
            or suite_val in {"catalog", "all"}
            or has_recorded_eval_contract
        )
        if enforce_eval_contract:
            recorded_contract = report.get("eval_contract_sha256")
            current_contract = _eval_contract_hash(include_domains=include_domains)
            if recorded_contract is None:
                return (
                    f"{report_name} records no eval_contract_sha256, so its domain verifier "
                    "contract cannot be verified against the current code."
                )
            if recorded_contract != current_contract:
                return (
                    f"{report_name} was generated under evaluation contract {recorded_contract}, "
                    f"but the current verifier computes {current_contract}.\n"
                    "       Comparing against changed domain detectors would measure verifier drift "
                    "rather than judge agreement. Re-generate the report first."
                )
    return None


def main() -> int:
    configure_utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--report", type=Path, default=ROOT / "layer3-live-s3.json")
    ap.add_argument("--suite", default=None, choices=["bullet", "catalog", "all"],
                    help="task suite ('bullet', 'catalog', or 'all'); auto-detected from report when omitted")
    ap.add_argument("--tasks", type=Path, default=None,
                    help="explicit task spec JSON path (overrides --suite file selection)")
    ap.add_argument("--out", "--json", dest="out", type=Path, default=None,
                    help="write the agreement result as JSON")
    ap.add_argument("--second-base-url", default=None,
                    help="override SECOND_JUDGE_BASE_URL / LLM_BASE_URL")
    ap.add_argument("--second-model", default=None,
                    help="override SECOND_JUDGE_MODEL / LLM_MODEL")
    args = ap.parse_args()

    report = json.loads(args.report.read_text(encoding="utf-8"))
    suite = args.suite or report.get("suite", "bullet")
    try:
        spec = load_task_spec(suite=suite, tasks_path=args.tasks)
    except (ValueError, OSError, json.JSONDecodeError) as exc:
        print(f"FATAL: cannot load task spec: {exc}", file=sys.stderr)
        return 2

    # Validate report provenance BEFORE resolving credentials so stale reports
    # fail deterministically with exit 2 even on credential-free cold clones.
    problem = provenance_problem(
        report,
        spec,
        args.report.name,
        require_task_set_sha256=(args.tasks is not None or suite in {"catalog", "all"}),
        require_eval_contract_sha256=(args.tasks is not None or suite in {"catalog", "all"}),
    )
    if problem is not None:
        print(f"FATAL: {problem}", file=sys.stderr)
        return 2

    cfg = load_env(
        second_model=args.second_model,
        second_base_url=args.second_base_url,
    )
    judge = SecondJudge(cfg["model"], cfg["base_url"], cfg["api_key"])
    score_params = inspect.signature(judge.score).parameters
    accepts_archetype = "archetype" in score_params or any(
        p.kind == inspect.Parameter.VAR_KEYWORD for p in score_params.values()
    )

    pairs: list[dict] = []
    for result in report.get("results", []):
        skill_data = spec["skills"][result["skill"]]
        rubric = resolve_skill_rubric(skill_data, spec)
        rubric_fp = _effective_rubric_hash(rubric, include_disabled=False)
        active = [c for c in rubric["criteria"] if c.get("enabled", True) and c["weight"] > 0]
        arch = skill_data.get("archetype") or result.get("archetype") or "bullet"
        meta = {t["id"]: t for t in skill_data["tasks"]}
        for t in result.get("tasks", []):
            task = meta[t["id"]]
            candidate = t["candidates"]["0"]
            seed0_placeholders = classify_placeholders(candidate)
            for c in active:
                if c["key"] not in t.get("criteria", {}):
                    continue
                primary_raw = t["criteria"][c["key"]]["samples"][0]
                if accepts_archetype and arch != "bullet":
                    second_raw = judge.score(c, task, candidate, archetype=arch)
                else:
                    second_raw = judge.score(c, task, candidate)
                primary_capped = apply_placeholder_cap(c["key"], primary_raw, seed0_placeholders)
                second_capped = apply_placeholder_cap(c["key"], second_raw, seed0_placeholders)
                pairs.append({
                    "skill": result["skill"],
                    "archetype": arch,
                    "rubric": arch,
                    "rubric_fingerprint": rubric_fp,
                    "task": t["id"],
                    "criterion": c["key"],
                    "primary": primary_raw,
                    "second": second_raw,
                    "primary_capped": primary_capped,
                    "second_capped": second_capped,
                })

    if not pairs:
        print("FATAL: report contains 0 active criterion-task pairs to compare.", file=sys.stderr)
        return 2

    deltas = [abs(p["primary"] - p["second"]) for p in pairs]
    exact = sum(1 for p in pairs if p["primary"] == p["second"])
    post_cap_deltas = [abs(p["primary_capped"] - p["second_capped"]) for p in pairs]
    post_cap_exact = sum(1 for p in pairs if p["primary_capped"] == p["second_capped"])
    distinct_fps = {p["rubric_fingerprint"] for p in pairs}
    multi_rubric = len(distinct_fps) > 1
    arch_to_fps: dict[str, set[str]] = {}
    for p in pairs:
        arch_to_fps.setdefault(p["archetype"], set()).add(p["rubric_fingerprint"])
    per_criterion: dict[str, list[int]] = {}
    post_cap_per_criterion: dict[str, list[float]] = {}
    for p in pairs:
        if not multi_rubric:
            group_key = p["criterion"]
        elif len(arch_to_fps[p["archetype"]]) > 1:
            group_key = f"{p['archetype']}[{p['rubric_fingerprint'][:6]}]:{p['criterion']}"
        else:
            group_key = f"{p['archetype']}:{p['criterion']}"
        per_criterion.setdefault(group_key, []).append(
            abs(p["primary"] - p["second"])
        )
        post_cap_per_criterion.setdefault(group_key, []).append(
            abs(p["primary_capped"] - p["second_capped"])
        )

    print("=" * 72)
    print(f"INTER-JUDGE AGREEMENT   primary vs {judge.model}")
    print("=" * 72)
    print(f"  judgements compared          : {len(pairs)} ({judge.calls} calls)")
    print(f"  exact agreement (raw seed 0) : {exact}/{len(pairs)} "
          f"({100 * exact / len(pairs):.1f}%)")
    print(f"  mean |delta| (raw seed 0)    : {st.mean(deltas):.2f} / 10")
    print(f"  worst difference (raw)       : {max(deltas)}")
    print(f"  exact agreement (post-cap s0): {post_cap_exact}/{len(pairs)} "
          f"({100 * post_cap_exact / len(pairs):.1f}%)")
    print(f"  mean |delta| (post-cap s0)   : {st.mean(post_cap_deltas):.2f} / 10")
    print()
    print("  per criterion -- a high value means the anchor is ambiguous:")
    for key, ds in sorted(per_criterion.items(), key=lambda kv: -st.mean(kv[1])):
        verdict = "AMBIGUOUS" if st.mean(ds) >= 3.0 else (
            "weak" if st.mean(ds) >= 1.5 else "usable")
        post_m = st.mean(post_cap_per_criterion[key])
        print(f"    {key:<16} n={len(ds):<4} mean|delta|={st.mean(ds):.2f}  "
              f"post_cap={post_m:.2f}  max={max(ds):<4} {verdict}")

    big = [p for p in pairs if abs(p["primary"] - p["second"]) >= 5]
    print()
    print(f"  disagreements >= 5 points: {len(big)}")
    for p in big[:10]:
        print(f"    {p['skill']:<22}{p['task']:<16}{p['criterion']:<15}"
              f"primary={p['primary']}  second={p['second']}")

    worst = max(per_criterion, key=lambda k: st.mean(per_criterion[k]))
    post_cap_worst = max(post_cap_per_criterion, key=lambda k: st.mean(post_cap_per_criterion[k]))
    print()
    print(f"  Weakest criterion: {worst} (mean |delta| {st.mean(per_criterion[worst]):.2f}).")
    print("  Scores on that criterion should not be quoted as precise until its")
    print("  anchors distinguish the levels better.")

    if args.out:
        args.out.write_text(json.dumps({
            "second_judge": judge.model,
            "second_base_url": judge.base,
            "compared": len(pairs),
            "exact_agreement_pct": round(100 * exact / len(pairs), 1),
            "mean_abs_delta": round(st.mean(deltas), 2),
            "worst_delta": max(deltas),
            "per_criterion_mean_delta": {k: round(st.mean(v), 2)
                                        for k, v in per_criterion.items()},
            "weakest_criterion": worst,
            "post_cap_exact_agreement_pct": round(100 * post_cap_exact / len(pairs), 1),
            "post_cap_mean_abs_delta": round(st.mean(post_cap_deltas), 2),
            "post_cap_worst_delta": max(post_cap_deltas),
            "post_cap_per_criterion_mean_delta": {
                k: round(st.mean(v), 2) for k, v in post_cap_per_criterion.items()
            },
            "post_cap_weakest_criterion": post_cap_worst,
            "pairs": pairs,
        }, indent=2), encoding="utf-8")
        print(f"\n  written to {args.out}")
    print("=" * 72)
    return 0


if __name__ == "__main__":
    sys.exit(main())