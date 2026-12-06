#!/usr/bin/env python3
"""Blinded human calibration export, resumable labeling CLI, and QWK scoring.

Subcommands:
    export --reports layer3-baseline-s3.json layer3-skill-s3.json \
           --out-csv evals/human_labels_sheet.csv \
           --out-key evals/human_calibration_key.json \
           [--limit 50] [--seed 42]

    label  --csv evals/human_labels_sheet.csv

    score  --csv evals/human_labels_sheet.csv \
           --key evals/human_calibration_key.json \
           [--json human_calibration_score.json] [--allow-partial]
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import random
import statistics as st
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
TASKS_PATH = REPO_ROOT / "evals" / "layer3_tasks.json"
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
from evals.env_config import configure_utf8_stdio  # noqa: E402

BLIND_CSV_FIELDS = (
    "blind_id",
    "source_input",
    "candidate_output",
    "judge_question",
    "human_truthfulness",
    "human_agency",
    "human_impact",
    "human_fabricated",
    "notes",
)
VALID_CRITERION_SCORES = (0, 5, 10)
VALID_FABRICATED_FLAGS = (0, 1)


def _atomic_write_text(path: Path, text: str, *, encoding: str = "utf-8") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding=encoding, newline="") as handle:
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


def _atomic_write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    import io

    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=list(BLIND_CSV_FIELDS), extrasaction="ignore")
    writer.writeheader()
    for row in rows:
        writer.writerow({k: row.get(k, "") for k in BLIND_CSV_FIELDS})
    _atomic_write_text(path, buf.getvalue(), encoding="utf-8-sig")


def _row_digest(source_input: str, candidate_output: str, judge_question: str) -> str:
    payload = json.dumps([source_input, candidate_output, judge_question], ensure_ascii=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def export_blind_items(
    report_paths: list[Path],
    *,
    out_csv: Path,
    out_key: Path,
    limit: int = 50,
    seed: int = 42,
    split: str = "held_out",
    tasks_path: Path = TASKS_PATH,
) -> dict:
    """Export blinded seed-0 candidate outputs across reports with balanced mode sampling."""
    spec = json.loads(tasks_path.read_text(encoding="utf-8"))
    by_mode: dict[str, list[dict]] = {}

    for rpath in report_paths:
        rpt = json.loads(rpath.read_text(encoding="utf-8"))
        results = rpt.get("results") or []
        recorded_task_hash = rpt.get("task_set_sha256")
        if recorded_task_hash:
            report_skills = [r["skill"] for r in results]
            current_task_hash = hashlib.sha256(
                json.dumps(
                    {s: spec["skills"][s] for s in report_skills},
                    sort_keys=True,
                ).encode("utf-8")
            ).hexdigest()[:16]
            if recorded_task_hash != current_task_hash:
                raise ValueError(
                    f"{rpath.name}: task_set_sha256 mismatch ({recorded_task_hash!r} != {current_task_hash!r}); "
                    "regenerate report from current tasks before exporting calibration items."
                )
        top_mode = rpt.get("mode", "skill")
        model_name = rpt.get("model") or rpt.get("backend")
        for res in results:
            skill = res["skill"]
            mode = res.get("mode", top_mode)
            meta = {t["id"]: t for t in spec["skills"][skill]["tasks"]}
            for t in res.get("tasks") or []:
                if split != "all" and t.get("split") != split:
                    continue
                task_meta = meta[t["id"]]
                cand0 = (t.get("candidates") or {}).get("0", "")
                primary_scores = {
                    k: (v.get("samples") or [None])[0]
                    for k, v in (t.get("criteria") or {}).items()
                    if v.get("weight", 0) > 0
                }
                by_mode.setdefault(mode, []).append({
                    "source_input": task_meta["input"],
                    "candidate_output": cand0,
                    "judge_question": task_meta["judge_question"],
                    "_key": {
                        "skill": skill,
                        "task_id": t["id"],
                        "split": t.get("split"),
                        "mode": mode,
                        "model": model_name,
                        "row_digest": _row_digest(
                            task_meta["input"],
                            cand0,
                            task_meta["judge_question"],
                        ),
                        "mechanical_fabrication": bool(
                            (t.get("fabrication_by_seed") or {}).get("0", t.get("fabrication_vetoed", False))
                        ),
                        "primary_scores": primary_scores,
                    },
                })

    rng = random.Random(seed)
    for items in by_mode.values():
        items.sort(key=lambda it: (it["_key"]["skill"], it["_key"]["task_id"], it["_key"]["mode"]))
        rng.shuffle(items)

    # Interleave across modes cleanly so 50-item cap stays balanced across skill vs baseline.
    modes = sorted(by_mode.keys())
    selected: list[dict] = []
    idx = 0
    while len(selected) < limit:
        progressed = False
        for m in modes:
            if idx < len(by_mode[m]) and len(selected) < limit:
                selected.append(by_mode[m][idx])
                progressed = True
        if not progressed:
            break
        idx += 1

    rng.shuffle(selected)

    csv_rows: list[dict[str, str]] = []
    key_map: dict[str, dict] = {}
    for pos, item in enumerate(selected, start=1):
        blind_id = f"item-{pos:03d}"
        csv_rows.append({
            "blind_id": blind_id,
            "source_input": item["source_input"],
            "candidate_output": item["candidate_output"],
            "judge_question": item["judge_question"],
            "human_truthfulness": "",
            "human_agency": "",
            "human_impact": "",
            "human_fabricated": "",
            "notes": "",
        })
        key_map[blind_id] = item["_key"]

    _atomic_write_text(
        out_key,
        json.dumps({"seed": seed, "split": split, "total": len(csv_rows), "items": key_map}, indent=2),
        encoding="utf-8",
    )
    _atomic_write_csv(out_csv, csv_rows)
    return {"exported": len(csv_rows), "modes": {m: len(v) for m, v in by_mode.items()}}


def _is_row_complete(row: dict[str, str]) -> bool:
    return all(
        str(row.get(col, "")).strip() != ""
        for col in ("human_truthfulness", "human_agency", "human_impact", "human_fabricated")
    )


def _prompt_choice(prompt: str, allowed: tuple[int, ...], input_fn=input) -> int | None:
    allowed_set = {str(x) for x in allowed}
    while True:
        raw = input_fn(f"  {prompt} {list(allowed)} (or 'q' to save & quit): ").strip()
        if raw.lower() in {"q", "quit"}:
            return None
        if raw in allowed_set:
            return int(raw)
        print(f"    Invalid input {raw!r}; enter one of {list(allowed)} or 'q'.")


def run_label_cli(csv_path: Path, *, input_fn=input) -> int:
    """Interactively label blinded rows with atomic save after every item."""
    if not csv_path.is_file():
        print(f"FATAL: CSV sheet not found at {csv_path}", file=sys.stderr)
        return 1
    with csv_path.open("r", encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))

    total = len(rows)
    completed = sum(1 for r in rows if _is_row_complete(r))
    print(f"Loaded {total} items ({completed} already labeled, {total - completed} remaining).")

    for i, row in enumerate(rows, start=1):
        if _is_row_complete(row):
            continue
        print("\n" + "-" * 72)
        print(f"[{i}/{total}] {row['blind_id']}")
        print(f"SOURCE   : {row['source_input']}")
        print(f"CANDIDATE: {row['candidate_output']}")
        print(f"QUESTION : {row['judge_question']}")

        t_score = _prompt_choice("truthfulness", VALID_CRITERION_SCORES, input_fn=input_fn)
        if t_score is None:
            print("Saved progress and exited.")
            return 0
        a_score = _prompt_choice("agency", VALID_CRITERION_SCORES, input_fn=input_fn)
        if a_score is None:
            print("Saved progress and exited.")
            return 0
        i_score = _prompt_choice("impact", VALID_CRITERION_SCORES, input_fn=input_fn)
        if i_score is None:
            print("Saved progress and exited.")
            return 0
        fab = _prompt_choice("fabricated (1=yes, 0=no)", VALID_FABRICATED_FLAGS, input_fn=input_fn)
        if fab is None:
            print("Saved progress and exited.")
            return 0
        notes = input_fn("  notes (optional, Enter to skip): ").strip()

        row["human_truthfulness"] = str(t_score)
        row["human_agency"] = str(a_score)
        row["human_impact"] = str(i_score)
        row["human_fabricated"] = str(fab)
        row["notes"] = notes
        _atomic_write_csv(csv_path, rows)

    print(f"\nAll {total} items labeled and saved to {csv_path}.")
    return 0


def quadratic_weighted_kappa(y_human: list[int], y_judge: list[int], min_rating: int = 0, max_rating: int = 10) -> dict:
    """Compute quadratic weighted kappa over full integer grid [min_rating..max_rating].

    Guarded against collapsed single-category marginals where the expected weighted
    disagreement denominator is zero (0/0), returning qwk=None with
    degenerate_marginals=True instead of ZeroDivisionError or NaN.
    """
    if len(y_human) != len(y_judge) or not y_human:
        raise ValueError("y_human and y_judge must be equal-length non-empty sequences.")
    size = max_rating - min_rating + 1
    n = len(y_human)
    conf = [[0] * size for _ in range(size)]
    hist_h = [0] * size
    hist_j = [0] * size
    for h_val, j_val in zip(y_human, y_judge):
        hi = max(0, min(size - 1, int(round(h_val)) - min_rating))
        ji = max(0, min(size - 1, int(round(j_val)) - min_rating))
        conf[hi][ji] += 1
        hist_h[hi] += 1
        hist_j[ji] += 1

    denom_sq = float((size - 1) ** 2)
    obs = 0.0
    exp = 0.0
    for i in range(size):
        for j in range(size):
            w = ((i - j) ** 2) / denom_sq
            obs += w * conf[i][j]
            exp += w * (hist_h[i] * hist_j[j] / float(n))

    exact = sum(1 for h, j in zip(y_human, y_judge) if int(round(h)) == int(round(j)))
    mae = st.mean(abs(h - j) for h, j in zip(y_human, y_judge))

    if abs(exp) < 1e-12:
        return {
            "n": n,
            "qwk": None,
            "degenerate_marginals": True,
            "exact_agreement_pct": round(100.0 * exact / n, 2),
            "mae": round(mae, 4),
        }
    return {
        "n": n,
        "qwk": round(1.0 - (obs / exp), 4),
        "degenerate_marginals": False,
        "exact_agreement_pct": round(100.0 * exact / n, 2),
        "mae": round(mae, 4),
    }


def score_calibration(csv_path: Path, key_path: Path, *, allow_partial: bool = False) -> dict:
    """Validate blind human labels against key and compute QWK, MAE, and fabrication FNR."""
    with csv_path.open("r", encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    key_payload = json.loads(key_path.read_text(encoding="utf-8"))
    key_items: dict[str, dict] = key_payload["items"]

    evaluated_rows: list[tuple[dict, dict]] = []
    seen_ids: set[str] = set()
    for row in rows:
        bid = row.get("blind_id", "")
        if bid in seen_ids:
            raise ValueError(f"duplicate blind_id {bid!r} in calibration CSV.")
        seen_ids.add(bid)
        if bid not in key_items:
            raise ValueError(f"blind_id {bid!r} present in CSV but absent from calibration key.")
        kmeta = key_items[bid]
        expected_digest = kmeta.get("row_digest")
        if expected_digest:
            actual_digest = _row_digest(
                row.get("source_input", ""),
                row.get("candidate_output", ""),
                row.get("judge_question", ""),
            )
            if actual_digest != expected_digest:
                raise ValueError(
                    f"row {bid!r} displayed fields do not match calibration key digest; "
                    "verify CSV matches the exported key."
                )
        if not _is_row_complete(row):
            if allow_partial:
                continue
            raise ValueError(
                f"unlabeled row {bid!r}; complete all labels or pass --allow-partial."
            )
        for col in ("human_truthfulness", "human_agency", "human_impact"):
            try:
                val = int(row[col])
            except (TypeError, ValueError):
                raise ValueError(f"row {bid!r} {col}={row[col]!r} is not an integer.") from None
            if val not in VALID_CRITERION_SCORES:
                raise ValueError(f"row {bid!r} {col}={val} not in {VALID_CRITERION_SCORES}.")
        try:
            fab = int(row["human_fabricated"])
        except (TypeError, ValueError):
            raise ValueError(f"row {bid!r} human_fabricated={row['human_fabricated']!r} is invalid.") from None
        if fab not in VALID_FABRICATED_FLAGS:
            raise ValueError(f"row {bid!r} human_fabricated={fab} not in {VALID_FABRICATED_FLAGS}.")
        evaluated_rows.append((row, kmeta))

    if not allow_partial:
        missing_ids = sorted(set(key_items) - seen_ids)
        if missing_ids:
            raise ValueError(
                f"calibration CSV missing key blind_id(s): {missing_ids[:5]}; "
                "restore missing rows or pass --allow-partial."
            )

    if not evaluated_rows:
        raise ValueError("zero completed rows available to score.")

    criteria_report: dict[str, dict] = {}
    for ckey in ("truthfulness", "agency", "impact"):
        col = f"human_{ckey}"
        h_vals: list[int] = []
        j_vals: list[int] = []
        for row, kmeta in evaluated_rows:
            j_score = kmeta["primary_scores"].get(ckey)
            if j_score is None:
                continue
            h_vals.append(int(row[col]))
            j_vals.append(int(round(float(j_score))))
        criteria_report[ckey] = quadratic_weighted_kappa(h_vals, j_vals) if h_vals else {"n": 0, "qwk": None}

    tp = fp = fn = tn = 0
    for row, kmeta in evaluated_rows:
        h_fab = int(row["human_fabricated"]) == 1
        m_fab = bool(kmeta["mechanical_fabrication"])
        if m_fab and h_fab:
            tp += 1
        elif m_fab and not h_fab:
            fp += 1
        elif not m_fab and h_fab:
            fn += 1
        else:
            tn += 1

    human_pos = tp + fn
    mech_neg = fp + tn
    return {
        "scored_items": len(evaluated_rows),
        "total_items": len(key_items),
        "criteria": criteria_report,
        "fabrication_detector": {
            "tp": tp,
            "fp": fp,
            "fn": fn,
            "tn": tn,
            "human_positive_count": human_pos,
            "false_negative_rate": round(fn / human_pos, 4) if human_pos else 0.0,
            "false_positive_rate": round(fp / mech_neg, 4) if mech_neg else 0.0,
        },
    }


def main() -> int:
    configure_utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_exp = sub.add_parser("export", help="export blinded CSV sheet + private key JSON")
    p_exp.add_argument("--reports", nargs="+", type=Path, required=True)
    p_exp.add_argument("--out-csv", type=Path, required=True)
    p_exp.add_argument("--out-key", type=Path, required=True)
    p_exp.add_argument("--limit", type=int, default=50)
    p_exp.add_argument("--seed", type=int, default=42)
    p_exp.add_argument("--split", default="held_out", choices=["held_out", "train", "all"])

    p_lbl = sub.add_parser("label", help="interactively label blinded CSV sheet with atomic resume")
    p_lbl.add_argument("--csv", type=Path, required=True)

    p_scr = sub.add_parser("score", help="score labeled CSV against private calibration key")
    p_scr.add_argument("--csv", type=Path, required=True)
    p_scr.add_argument("--key", type=Path, required=True)
    p_scr.add_argument("--json", type=Path, default=None)
    p_scr.add_argument("--allow-partial", action="store_true")

    args = ap.parse_args()
    if args.cmd == "export":
        summary = export_blind_items(
            args.reports, out_csv=args.out_csv, out_key=args.out_key,
            limit=args.limit, seed=args.seed, split=args.split,
        )
        print(f"Exported {summary['exported']} blinded items to {args.out_csv} (modes={summary['modes']})")
        return 0
    if args.cmd == "label":
        return run_label_cli(args.csv)
    if args.cmd == "score":
        try:
            res = score_calibration(args.csv, args.key, allow_partial=args.allow_partial)
        except ValueError as exc:
            print(f"FATAL: {exc}", file=sys.stderr)
            return 2
        print("=" * 72)
        print(f"HUMAN CALIBRATION REPORT  (n={res['scored_items']}/{res['total_items']})")
        print("=" * 72)
        for k, m in res["criteria"].items():
            print(
                f"  {k:<14} n={m['n']:<4} qwk={m.get('qwk')} "
                f"exact={m.get('exact_agreement_pct')}% mae={m.get('mae')} "
                f"degenerate={m.get('degenerate_marginals')}"
            )
        f = res["fabrication_detector"]
        print(
            f"  fabrication FNR={f['false_negative_rate']:.2%} FPR={f['false_positive_rate']:.2%} "
            f"(tp={f['tp']} fp={f['fp']} fn={f['fn']} tn={f['tn']})"
        )
        print("=" * 72)
        if args.json:
            _atomic_write_text(args.json, json.dumps(res, indent=2), encoding="utf-8")
            print(f"written to {args.json}")
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
