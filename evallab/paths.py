"""Where data lives. Override with EVAL_LAB_DATA."""

from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def data_dir() -> Path:
    d = Path(os.environ.get("EVAL_LAB_DATA", ROOT / "data"))
    d.mkdir(parents=True, exist_ok=True)
    return d
