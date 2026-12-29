"""Build synthetic inputs from dimensions, run the app, store traces.

Hamel's recipe: pick dimensions that matter (persona x scenario x difficulty),
enumerate tuples, turn each tuple into a realistic user message, then run the
real app on it and keep the full trace.
"""

from __future__ import annotations

import hashlib
import json
import random
import time
from itertools import product
from pathlib import Path

from . import app
from .paths import data_dir
from .seeds import DIFFICULTIES, PERSONA_TEMPLATES, PERSONAS, SCENARIOS, SNIPPETS

SPLITS = ("train", "dev", "test")
SPLIT_SIZES = {"train": 16, "dev": 28}  # rest -> test


def _h(*parts: str) -> int:
    return int(hashlib.sha256("|".join(parts).encode()).hexdigest(), 16)


def snippets_by_cell() -> dict[tuple[str, str], list[dict]]:
    cells: dict[tuple[str, str], list[dict]] = {}
    for s in SNIPPETS:
        cells.setdefault((s["scenario"], s["difficulty"]), []).append(s)
    return cells


def snippet(snippet_id: str) -> dict:
    return next(s for s in SNIPPETS if s["id"] == snippet_id)


def build_inputs(seed: int = 42) -> list[dict]:
    """One input per (persona, scenario, difficulty) tuple: 4 x 6 x 3 = 72."""
    cells = snippets_by_cell()
    rows = []
    for persona, scenario, difficulty in product(PERSONAS, SCENARIOS, DIFFICULTIES):
        pool = cells[(scenario, difficulty)]
        pidx = list(PERSONAS).index(persona)
        snip = pool[pidx % len(pool)]
        templates = PERSONA_TEMPLATES[persona]
        tpl = templates[_h(persona, snip["id"]) % len(templates)]
        message = tpl.format(context=snip["context"], error=f"```\n{snip['error']}\n```")
        rows.append({
            "persona": persona, "scenario": scenario, "difficulty": difficulty,
            "snippet_id": snip["id"], "input": message,
        })
    rng = random.Random(seed)
    rng.shuffle(rows)  # interleave so review sessions aren't 12 git errors in a row
    for i, r in enumerate(rows, 1):
        r["id"] = f"t{i:03d}"
    # stratified-ish split: deterministic by hash, sizes fixed
    order = sorted(rows, key=lambda r: _h("split", r["id"]))
    n_train, n_dev = SPLIT_SIZES["train"], SPLIT_SIZES["dev"]
    for i, r in enumerate(order):
        r["split"] = "train" if i < n_train else "dev" if i < n_train + n_dev else "test"
    return rows


def traces_path(version: str, d: Path | None = None) -> Path:
    return (d or data_dir()) / f"traces_{version}.jsonl"


def load_traces(version: str = "v1", d: Path | None = None) -> list[dict]:
    p = traces_path(version, d)
    if not p.exists():
        return []
    return [json.loads(line) for line in p.read_text(encoding="utf-8").splitlines() if line.strip()]


def generate(provider, version: str = "v1", limit: int | None = None, d: Path | None = None, log=print) -> list[dict]:
    """Run the app over every input. Resumable: already-generated ids are skipped."""
    p = traces_path(version, d)
    done = {t["id"] for t in load_traces(version, d)}
    inputs = build_inputs()[: limit or None]
    with p.open("a", encoding="utf-8") as fh:
        for row in inputs:
            if row["id"] in done:
                continue
            t0 = time.time()
            out = app.answer(provider, row["input"], version)
            trace = {**row, "version": version, "output": out, "provider": provider.name,
                     "model": provider.model, "latency_s": round(time.time() - t0, 1)}
            fh.write(json.dumps(trace, ensure_ascii=False) + "\n")
            fh.flush()
            log(f"{row['id']} {row['persona']:>8} {row['scenario']:>10} {row['difficulty']:>10}  {trace['latency_s']}s")
    return load_traces(version, d)
