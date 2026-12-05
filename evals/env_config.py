"""Shared environment resolution and Windows UTF-8 console helpers for eval CLIs."""
from __future__ import annotations

import os
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


def configure_utf8_stdio() -> None:
    """Reconfigure stdout/stderr to UTF-8 with safe fallback on Windows cp1252."""
    for stream_name in ("stdout", "stderr"):
        stream = getattr(sys, stream_name, None)
        if stream is not None and hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except (OSError, ValueError):
                pass


def parse_dotenv(path: Path) -> dict[str, str]:
    """Parse key=value lines from a .env file without mutating os.environ."""
    values: dict[str, str] = {}
    if not path.is_file():
        return values
    for raw_line in path.read_text(encoding="utf-8-sig", errors="replace").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        key = k.strip()
        val = v.strip()
        if len(val) >= 2 and ((val[0] == val[-1] == '"') or (val[0] == val[-1] == "'")):
            val = val[1:-1]
        values[key] = val
    return values


def resolve_env(
    keys: tuple[str, ...] | None = None,
    *,
    repo_root: Path = REPO_ROOT,
) -> dict[str, str]:
    """Resolve configuration with strict precedence: os.environ > repo .env.

    Respects VAELOOM_NO_DOTENV=1 so isolated tests never absorb a local .env file.
    Does not inspect sibling repositories outside this repo root.
    """
    merged: dict[str, str] = {}
    no_dotenv = os.environ.get("VAELOOM_NO_DOTENV", "").strip().lower() in {"1", "true", "yes"}
    if not no_dotenv:
        merged.update(parse_dotenv(repo_root / ".env"))
    for k, v in os.environ.items():
        if v:
            merged[k] = v
    if keys is None:
        return merged
    return {k: merged[k].strip() for k in keys if merged.get(k, "").strip()}
