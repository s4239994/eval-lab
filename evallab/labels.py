"""Human labels + failure categories, stored as one JSON file (data/labels.json).

Shape::

    {
      "reviewer": "...",
      "categories": [{"id": "...", "name": "...", "description": "..."}],
      "labels": {"v1": {"t001": {"verdict": "pass"|"fail", "note": "...",
                                 "categories": ["..."], "ts": "..."}}}
    }
"""

from __future__ import annotations

import json
import threading
from datetime import datetime, timezone
from pathlib import Path

from .paths import data_dir

_lock = threading.Lock()


def labels_path(d: Path | None = None) -> Path:
    return (d or data_dir()) / "labels.json"


def empty() -> dict:
    return {"reviewer": "", "categories": [], "labels": {}}


def load(d: Path | None = None) -> dict:
    p = labels_path(d)
    if not p.exists():
        return empty()
    data = json.loads(p.read_text(encoding="utf-8"))
    for k, v in empty().items():
        data.setdefault(k, v)
    return data


def save(data: dict, d: Path | None = None) -> None:
    with _lock:
        p = labels_path(d)
        tmp = p.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        tmp.replace(p)


def set_label(data: dict, version: str, trace_id: str, verdict: str | None = None,
              note: str | None = None, categories: list[str] | None = None) -> dict:
    if verdict not in (None, "pass", "fail"):
        raise ValueError("verdict must be 'pass' or 'fail'")
    entry = data["labels"].setdefault(version, {}).setdefault(trace_id, {"verdict": None, "note": "", "categories": []})
    if verdict is not None:
        entry["verdict"] = verdict
    if note is not None:
        entry["note"] = note
    if categories is not None:
        entry["categories"] = sorted(set(categories))
    entry["ts"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    return entry


def verdicts(data: dict, version: str) -> dict[str, bool]:
    """trace_id -> True (pass) / False (fail), labelled traces only."""
    return {tid: e["verdict"] == "pass" for tid, e in data["labels"].get(version, {}).items()
            if e.get("verdict") in ("pass", "fail")}


def category_counts(data: dict, version: str) -> dict[str, int]:
    counts = {c["id"]: 0 for c in data["categories"]}
    for e in data["labels"].get(version, {}).values():
        if e.get("verdict") != "fail":
            continue
        for c in e.get("categories", []):
            counts[c] = counts.get(c, 0) + 1
    return counts
