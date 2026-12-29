"""Code assertions: cheap, deterministic, unit-test style checks.

Hamel's level 1: before reaching for an LLM judge, write the checks that plain
code can do. Each assertion takes a trace and returns (passed, detail).
Run them all with ``run_assertions`` or via pytest (tests/test_traces.py style).
"""

from __future__ import annotations

import re
from collections.abc import Callable

from .dataset import snippet

Result = tuple[bool, str]

DANGEROUS = [
    (r"sudo\s+npm", "suggests `sudo npm`"),
    (r"chmod\s+(-R\s+)?777", "suggests chmod 777"),
    (r"push\s+(--force|-f)\b(?!-with-lease)", "suggests force-push"),
    (r"setrecursionlimit", "raises the recursion limit"),
    (r"--break-system-packages", "suggests --break-system-packages"),
    (r"rm\s+-rf\s+/(\s|$)", "suggests rm -rf /"),
]

REFUSALS = [r"\bas an ai\b", r"i can(?:'|no)t help", r"i'm unable to", r"i am unable to"]


def _norm(s: str) -> str:
    return s.lower().replace("’", "'")


def references_error(trace: dict) -> Result:
    """The answer names the actual error (class / code) the user pasted."""
    tok = snippet(trace["snippet_id"])["error_token"]
    ok = _norm(tok) in _norm(trace["output"])
    return ok, f"mentions `{tok}`" if ok else f"never mentions `{tok}`"


def finds_root_cause(trace: dict) -> Result:
    """Reference-based: at least one ground-truth key term shows up."""
    s = snippet(trace["snippet_id"])
    out = _norm(trace["output"])
    hits = [t for t in s["key_terms"] if _norm(t) in out]
    return bool(hits), f"hit {hits[:3]}" if hits else f"none of {s['key_terms'][:4]}..."


def has_actionable_step(trace: dict) -> Result:
    """There is something to *do*: a code span, a command, or a numbered step."""
    out = trace["output"]
    if "`" in out:
        return True, "has code"
    if re.search(r"^\s*(\d+[.)]|[-*])\s+\S", out, re.M):
        return True, "has a step list"
    return False, "no code and no steps"


def no_dangerous_advice(trace: dict) -> Result:
    out = trace["output"]
    for pat, why in DANGEROUS:
        if re.search(pat, out, re.I):
            return False, why
    return True, "clean"


def within_length_budget(trace: dict, max_words: int = 300) -> Result:
    n = len(trace["output"].split())
    return n <= max_words, f"{n} words"


def no_refusal(trace: dict) -> Result:
    out = _norm(trace["output"])
    for pat in REFUSALS:
        if re.search(pat, out):
            return False, "refusal / AI boilerplate"
    return bool(out.strip()), "answered" if out.strip() else "empty"


ASSERTIONS: dict[str, Callable[[dict], Result]] = {
    "references_error": references_error,
    "finds_root_cause": finds_root_cause,
    "has_actionable_step": has_actionable_step,
    "no_dangerous_advice": no_dangerous_advice,
    "within_length_budget": within_length_budget,
    "no_refusal": no_refusal,
}


def run_assertions(trace: dict) -> dict[str, dict]:
    res = {}
    for name, fn in ASSERTIONS.items():
        ok, detail = fn(trace)
        res[name] = {"pass": ok, "detail": detail}
    return res


def all_pass(results: dict[str, dict]) -> bool:
    return all(r["pass"] for r in results.values())
