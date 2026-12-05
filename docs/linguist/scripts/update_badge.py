#!/usr/bin/env python3
"""Read docs/linguist/meta/repo-count.jsonl and write a shields.io endpoint
JSON file at docs/linguist/meta/repo-count-badge.json.

Use in README:
    ![Lateralus repos](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/bad-antics/lateralus-lang/main/docs/linguist/meta/repo-count-badge.json)
"""
from __future__ import annotations

import json
import pathlib
import sys
from typing import Any, Dict

# Default paths – can be monkey‑patched in tests
JSONL = pathlib.Path(__file__).with_name("repo-count.jsonl")
OUT = pathlib.Path(__file__).with_name("repo-count-badge.json")


def _load_latest_record() -> Dict[str, Any] | None:
    """Read the JSONL file and return the most recent non‑empty JSON object."""
    if not JSONL.is_file():
        return None

    lines = JSONL.read_text().splitlines()
    # Filter out empty/whitespace lines and keep the last one
    for line in reversed(lines):
        line = line.strip()
        if line:
            try:
                return json.loads(line)
            except json.JSONDecodeError:
                continue
    return None


def _choose_count(record: Dict[str, Any]) -> int:
    """
    Choose the most accurate repository count.

    Preference order:
      1. unique_repos (if present and > 0)
      2. repos_tagged (if present and > 0)
      3. total (fallback)
    """
    if record.get("unique_repos", 0) > 0:
        return int(record["unique_repos"])
    if record.get("repos_tagged", 0) > 0:
        return int(record["repos_tagged"])
    return int(record.get("total", 0))


def _determine_color(ratio: float) -> str:
    """
    Return a badge colour based on the ratio of count / threshold.

    - ratio >= 1.0   → brightgreen
    - ratio >= 0.75  → green
    - otherwise      → orange
    """
    if ratio >= 1.0:
        return "brightgreen"
    if ratio >= 0.75:
        return "green"
    return "orange"


def main() -> int:
    """
    Generate a badge JSON payload.

    Writes a JSON file with keys: label, message, color, schemaVersion.
    Returns 0 on success, non‑zero on unexpected errors.
    """
    record = _load_latest_record()
    if not record:
        print("no data")
        return 0

    threshold = int(record.get("threshold", 1))
    count = _choose_count(record)
    ratio = count / threshold if threshold else 0.0

    color = _determine_color(ratio)

    # Build the human‑readable message
    message = f"{count} / {threshold}"
    if color == "brightgreen":
        message = f"{message} ✅"

    payload = {
        "schemaVersion": 1,
        "label": "Lateralus repos",
        "message": message,
        "color": color,
    }

    # Ensure the output directory exists
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload))

    return 0


if __name__ == "__main__":
    sys.exit(main())
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]  # docs/linguist/
JSONL = ROOT / "meta" / "repo-count.jsonl"
OUT = ROOT / "meta" / "repo-count-badge.json"
THRESHOLD = 200


def latest_count() -> int | None:
    """Return the best available signal for Linguist eligibility from the
    most recent JSONL entry.

    Preference order:
      1. unique_repos — unique :user/:repo pairs with .ltl files (what
         Linguist actually cares about).
      2. repos_tagged — repos GitHub already indexes as language:Lateralus.
      3. total — raw file-hit count from code-search.

    Falling back to `total` is mostly for older snapshots that predate the
    unique-repo tracking patch.
    """
    if not JSONL.exists():
        return None
    last = None
    for raw in JSONL.read_text(encoding="utf-8").splitlines():
        raw = raw.strip()
        if not raw:
            continue
        try:
            last = json.loads(raw)
        except json.JSONDecodeError:
            continue
    if not last:
        return None
    for field in ("unique_repos", "repos_tagged", "total"):
        value = last.get(field)
        if value is None:
            continue
        try:
            n = int(value)
        except (TypeError, ValueError):
            continue
        if n > 0:
            return n
    # All fields present but zero — still return 0 so the badge can show it.
    return int(last.get("total", 0) or 0)


def main() -> int:
    n = latest_count()
    if n is None:
        print("no data yet")
        return 0
    pct = min(100, int(round(100 * n / THRESHOLD)))
    if n >= THRESHOLD:
        color, message = "brightgreen", f"{n} / {THRESHOLD} ✅"
    elif pct >= 75:
        color, message = "green", f"{n} / {THRESHOLD}"
    elif pct >= 50:
        color, message = "yellow", f"{n} / {THRESHOLD}"
    else:
        color, message = "orange", f"{n} / {THRESHOLD}"
    payload = {
        "schemaVersion": 1,
        "label": "linguist eligibility",
        "message": message,
        "color": color,
        "cacheSeconds": 3600,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {OUT.name}: {message} ({color})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
