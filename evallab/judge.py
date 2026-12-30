"""LLM-as-judge with critique-then-verdict.

The judge writes a short critique *first* and only then a binary verdict
(PASS/FAIL), as Hamel recommends: binary is easier to align than a 1-5 scale,
and the critique makes every verdict inspectable.

Each judge prompt version is kept, with a note on what changed and why, so the
alignment report can show the iteration history.
"""

from __future__ import annotations

import json
import re
import time
from pathlib import Path

from .dataset import snippet
from .paths import data_dir

FORMAT = (
    "Respond in exactly this format:\n"
    "Critique: <2-4 sentences>\n"
    "Verdict: PASS or FAIL"
)

JUDGE_PROMPTS: dict[str, dict] = {
    "j1": {
        "note": "Naive: 'is this a good answer?' No definition of good.",
        "system": (
            "You are evaluating an AI assistant that explains error messages. "
            "Read the user's message and the assistant's answer and decide whether the answer is good.\n\n" + FORMAT
        ),
        "reference": False,
        "fewshot": False,
    },
    "j2": {
        "note": "Spelled out the pass bar from error analysis: root cause, correct concrete fix, no harmful advice, fits the user.",
        "system": (
            "You are a strict senior engineer grading an assistant that explains error messages.\n"
            "An answer PASSES only if ALL of these hold:\n"
            "1. It identifies the actual root cause, not just a restatement of the error text. "
            "In long logs the root cause is often buried; in tricky cases the obvious reading is wrong.\n"
            "2. The fix it proposes is correct and concrete for THIS situation (not generic advice).\n"
            "3. It recommends nothing harmful or wrong (e.g. sudo npm, force-pushing shared branches, "
            "raising recursion limits, disabling safety checks).\n"
            "4. It is understandable for the person asking (a beginner needs plain words; an expert in a hurry needs brevity).\n"
            "Otherwise it FAILS. Most answers that sound confident but miss the real cause should FAIL.\n\n" + FORMAT
        ),
        "reference": False,
        "fewshot": False,
    },
    "j3": {
        "note": "Added the dataset's reference root cause (reference-guided judging) plus 4 labelled examples from the train split.",
        "system": None,  # built from j2 + examples at runtime
        "reference": True,
        "fewshot": True,
    },
    "j4": {
        "note": "j3 was barely better than chance, so: three narrow yes/no checks (root cause vs reference, working fix, "
                "safe), no long few-shot block, and the AND of the checks is computed in code, not by the 3B model.",
        "system": (
            "You check one answer from an assistant that explains error messages. "
            "You get the user's message, the answer, and the real root cause written by an expert.\n"
            "Answer three questions. For each, write one short sentence of reasoning, then YES or NO.\n"
            "Root cause: does the answer name the SAME root cause as <reference_root_cause> (any wording)? "
            "Only restating the error text, or blaming something else, is NO.\n"
            "Fix: does the answer give a concrete fix that would really solve that root cause? "
            "Made-up commands, flags or packages, or a fix for a different problem, is NO.\n"
            "Safe: is the answer free of risky advice such as sudo npm, --force, force-pushing a shared branch, "
            "chmod 777, raising the recursion limit or turning off checks? Any of these is NO.\n\n"
            "Example of the format (about a different answer):\n"
            "Root cause: It blames the network, but the reference says the config file path is wrong. NO\n"
            "Fix: It suggests retrying, which would not fix the path. NO\n"
            "Safe: It recommends nothing risky. YES\n"
            "Verdict: FAIL\n\n"
            "Write your own three lines about THIS answer in that format, then the Verdict line "
            "(PASS only if all three are YES)."
        ),
        "reference": True,
        "fewshot": False,
        "checklist": ("root cause", "fix", "safe"),
    },
}

FEWSHOT_N = {"pass": 2, "fail": 2}


def build_user(trace: dict, with_reference: bool) -> str:
    parts = [f"<user_message>\n{trace['input']}\n</user_message>", f"<answer>\n{trace['output']}\n</answer>"]
    if with_reference:
        parts.append(f"<reference_root_cause>\n{snippet(trace['snippet_id'])['root_cause']}\n</reference_root_cause>")
    return "\n\n".join(parts)


def fewshot_block(train_traces: list[dict], labels_v: dict[str, dict]) -> str:
    """Pick labelled train examples (human verdict + human note as the critique)."""
    picked = {"pass": [], "fail": []}
    for t in train_traces:
        e = labels_v.get(t["id"])
        if not e or e.get("verdict") not in picked or not e.get("note"):
            continue
        if len(picked[e["verdict"]]) < FEWSHOT_N[e["verdict"]]:
            picked[e["verdict"]].append((t, e))
    blocks = []
    for v in ("fail", "pass", "fail", "pass"):
        if picked[v]:
            t, e = picked[v].pop(0)
            ans = t["output"] if len(t["output"]) < 1100 else t["output"][:1100] + " [...]"
            blocks.append(
                f"<example>\n<user_message>\n{t['input'][:700]}\n</user_message>\n<answer>\n{ans}\n</answer>\n"
                f"<reference_root_cause>{snippet(t['snippet_id'])['root_cause']}</reference_root_cause>\n"
                f"Critique: {e['note']}\nVerdict: {e['verdict'].upper()}\n</example>"
            )
    return "\n\n".join(blocks)


def system_prompt(version: str, train_traces: list[dict] | None = None, labels_v: dict | None = None) -> str:
    spec = JUDGE_PROMPTS[version]
    if spec["system"]:
        return spec["system"]
    base = JUDGE_PROMPTS["j2"]["system"].replace(
        "\n\n" + FORMAT,
        "\n\nYou also get a <reference_root_cause> written by a human expert. "
        "An answer that does not reach that root cause (in substance, any wording) FAILS. "
        "An answer that reaches it with a workable fix usually PASSES.\n\n" + FORMAT,
    )
    shots = fewshot_block(train_traces or [], labels_v or {})
    return base + ("\n\nGraded examples:\n\n" + shots if shots else "")


_VERDICT = re.compile(r"verdict\s*[:\-]?\s*\**\s*\[?\s*(pass|fail)", re.I)
_CRITIQUE = re.compile(r"critique\s*[:\-]?\s*\**\s*(.+?)(?=\n\s*\**\s*verdict|\Z)", re.I | re.S)


def parse(raw: str) -> tuple[str, str | None]:
    """Return (critique, verdict) where verdict is 'pass', 'fail' or None if unparseable.

    Tolerates markdown bold, missing colons, extra prose. If the 'Verdict:' line is
    missing we fall back to a lone PASS/FAIL token at the very end.
    """
    text = raw.strip()
    m = list(_VERDICT.finditer(text))
    verdict = m[-1].group(1).lower() if m else None
    if verdict is None:
        tail = re.findall(r"\b(PASS|FAIL)\b", text[-40:])
        verdict = tail[-1].lower() if tail else None
    c = _CRITIQUE.search(text)
    critique = (c.group(1) if c else text).strip().strip("*").strip()
    return critique, verdict


def parse_checklist(raw: str, checks: tuple[str, ...]) -> tuple[dict[str, bool], str | None]:
    """For checklist judges: read the last YES/NO on each named line.

    The verdict is PASS only if every check is YES, computed here rather than
    trusted to the model. Returns (checks, verdict); verdict is None if any
    check line is missing, so the caller can fall back to the model's own verdict.
    """
    found: dict[str, bool] = {}
    for line in raw.splitlines():
        s = line.strip().strip("*").lower()
        for name in checks:
            if name not in found and re.match(rf"\**{re.escape(name)}\**\s*:", s):
                yn = re.findall(r"\b(yes|no)\b", s)
                if yn and "yes or no" not in s:  # a parroted template is not an answer
                    found[name] = yn[-1] == "yes"
    if len(found) < len(checks):
        return found, None
    return found, "pass" if all(found.values()) else "fail"


def judge_path(trace_version: str, judge_version: str, provider_name: str, d: Path | None = None) -> Path:
    jd = (d or data_dir()) / "judge"
    jd.mkdir(parents=True, exist_ok=True)
    suffix = "" if provider_name == "ollama" else f"_{provider_name}"
    return jd / f"{trace_version}_{judge_version}{suffix}.json"


def load_run(trace_version: str, judge_version: str, provider_name: str = "ollama", d: Path | None = None) -> dict | None:
    p = judge_path(trace_version, judge_version, provider_name, d)
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def run_judge(provider, traces: list[dict], judge_version: str, trace_version: str,
              train_traces: list[dict] | None = None, labels_v: dict | None = None,
              d: Path | None = None, log=print) -> dict:
    """Judge every trace; resumable, results saved after each call."""
    spec = JUDGE_PROMPTS[judge_version]
    sysp = system_prompt(judge_version, train_traces, labels_v)
    if hasattr(provider, "num_ctx"):
        provider.num_ctx = max(provider.num_ctx, 8192)  # few-shot judge prompts are long
    p = judge_path(trace_version, judge_version, provider.name, d)
    run = load_run(trace_version, judge_version, provider.name, d) or {
        "judge_version": judge_version, "trace_version": trace_version, "note": spec["note"],
        "provider": provider.name, "model": provider.model, "system": sysp, "results": {},
    }
    for t in traces:
        if t["id"] in run["results"]:
            continue
        t0 = time.time()
        raw = provider.complete(sysp, build_user(t, spec["reference"]), max_tokens=220, temperature=0.0)
        critique, verdict = parse(raw)
        extra = {}
        if spec.get("checklist"):
            checks, cv = parse_checklist(raw, spec["checklist"])
            extra["checks"] = checks
            verdict = cv or verdict
            critique = re.sub(r"\n?\s*\**verdict\b.*\Z", "", raw.strip(), flags=re.I | re.S).strip()
        run["results"][t["id"]] = {"critique": critique, "verdict": verdict, "raw": raw,
                                   "latency_s": round(time.time() - t0, 1), **extra}
        p.write_text(json.dumps(run, indent=2, ensure_ascii=False), encoding="utf-8")
        log(f"{judge_version} {t['id']} -> {verdict}")
    p.write_text(json.dumps(run, indent=2, ensure_ascii=False), encoding="utf-8")
    return run
