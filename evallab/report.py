"""Alignment + report: turns traces, human labels, assertion results and judge runs
into one JSON document the dashboard renders (and a bundle for the static demo)."""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

from . import labels as labels_mod
from .app import PROMPTS
from .assertions import ASSERTIONS, all_pass, run_assertions
from .dataset import load_traces
from .judge import JUDGE_PROMPTS, load_run
from .metrics import bootstrap_corrected, confusion, corrected_pass_rate, tnr, tpr
from .paths import ROOT, data_dir
from .seeds import DIFFICULTIES, PERSONAS, SCENARIOS

# Picked on the dev split (best agreement and kappa of j1-j4), then reported on test.
FINAL_JUDGE = "j2"
DIMENSIONS = {"persona": PERSONAS, "scenario": SCENARIOS, "difficulty": DIFFICULTIES}


def _rate(xs: list[bool]) -> float | None:
    return sum(xs) / len(xs) if xs else None


def per_dimension(traces: list[dict], verdict: dict[str, bool]) -> dict:
    out = {}
    for dim, values in DIMENSIONS.items():
        rows = []
        for v in values:
            xs = [verdict[t["id"]] for t in traces if t[dim] == v and t["id"] in verdict]
            rows.append({"value": v, "n": len(xs), "pass": sum(xs), "rate": _rate(xs)})
        out[dim] = rows
    return out


def judge_verdicts(run: dict | None) -> dict[str, bool]:
    if not run:
        return {}
    return {tid: r["verdict"] == "pass" for tid, r in run["results"].items() if r["verdict"] in ("pass", "fail")}


def alignment(traces: list[dict], human: dict[str, bool], provider: str = "ollama", d: Path | None = None) -> dict:
    """Score every judge version on dev (iteration) and test (held out)."""
    by_split = defaultdict(list)
    for t in traces:
        by_split[t["split"]].append(t["id"])
    history = []
    for jv, spec in JUDGE_PROMPTS.items():
        run = load_run("v1", jv, provider, d)
        if not run:
            continue
        jverd = judge_verdicts(run)
        entry = {"version": jv, "note": spec["note"], "model": run.get("model"), "splits": {}}
        for split in ("dev", "test"):
            ids = [i for i in by_split[split] if i in human and i in jverd]
            if not ids:
                continue
            c = confusion([human[i] for i in ids], [jverd[i] for i in ids])
            unparsed = sum(1 for i in by_split[split] if i in run["results"] and run["results"][i]["verdict"] is None)
            entry["splits"][split] = {**c.as_dict(), "unparsed": unparsed}
        history.append(entry)
    return {"positive_class": "pass", "history": history}


def build_report(provider: str = "ollama", d: Path | None = None) -> dict:
    d = d or data_dir()
    lab = labels_mod.load(d)
    versions = [v for v in ("v1", "v2") if load_traces(v, d)]
    rep: dict = {"versions": {}, "categories": lab["categories"], "assertion_names": list(ASSERTIONS),
                 "prompts": {v: PROMPTS.get(v, "") for v in versions}, "final_judge": FINAL_JUDGE,
                 "judge_prompts": {k: {"note": v["note"]} for k, v in JUDGE_PROMPTS.items()}}
    for v in versions:
        traces = load_traces(v, d)
        human = labels_mod.verdicts(lab, v)
        asserts = {t["id"]: run_assertions(t) for t in traces}
        arates = {name: _rate([a[name]["pass"] for a in asserts.values()]) for name in ASSERTIONS}
        # how well does "all assertions pass" track the human verdict?
        ids = [t["id"] for t in traces if t["id"] in human]
        a_conf = confusion([human[i] for i in ids], [all_pass(asserts[i]) for i in ids]).as_dict() if ids else None
        per_assert_conf = {
            name: confusion([human[i] for i in ids], [asserts[i][name]["pass"] for i in ids]).as_dict() if ids else None
            for name in ASSERTIONS
        }
        final = judge_verdicts(load_run(v, FINAL_JUDGE, provider, d))
        vrep = {
            "n_traces": len(traces),
            "n_labeled": len(human),
            "human_pass_rate": _rate(list(human.values())),
            "categories": labels_mod.category_counts(lab, v),
            "per_dimension": per_dimension(traces, human),
            "assertions": {"rates": arates, "all_pass_rate": _rate([all_pass(a) for a in asserts.values()]),
                           "vs_human": a_conf, "per_assertion_vs_human": per_assert_conf},
            "judge": {"version": FINAL_JUDGE, "n": len(final), "raw_pass_rate": _rate(list(final.values())),
                      "per_dimension": per_dimension(traces, final) if final else None},
        }
        rep["versions"][v] = vrep
    if "v1" in versions:
        traces = load_traces("v1", d)
        human = labels_mod.verdicts(lab, "v1")
        rep["alignment"] = alignment(traces, human, provider, d)
        # corrected pass rate for each version using the final judge's held-out TPR/TNR
        test_ids = [t["id"] for t in traces if t["split"] == "test" and t["id"] in human]
        fj = judge_verdicts(load_run("v1", FINAL_JUDGE, provider, d))
        test_ids = [i for i in test_ids if i in fj]
        if test_ids:
            c = confusion([human[i] for i in test_ids], [fj[i] for i in test_ids])
            for v in versions:
                jv = judge_verdicts(load_run(v, FINAL_JUDGE, provider, d))
                if not jv or tpr(c) is None or tnr(c) is None:
                    continue
                obs = sum(jv.values()) / len(jv)
                ci = bootstrap_corrected([human[i] for i in test_ids], [fj[i] for i in test_ids], list(jv.values()))
                rep["versions"][v]["judge"]["corrected_pass_rate"] = corrected_pass_rate(obs, tpr(c), tnr(c))
                rep["versions"][v]["judge"]["corrected_ci"] = list(ci) if ci else None
    return rep


def build_bundle(provider: str = "ollama", d: Path | None = None) -> dict:
    d = d or data_dir()
    bundle = {"traces": {}, "assertions": {}, "judge": {}, "labels": labels_mod.load(d),
              "report": build_report(provider, d)}
    for v in ("v1", "v2"):
        traces = load_traces(v, d)
        if not traces:
            continue
        bundle["traces"][v] = traces
        bundle["assertions"][v] = {t["id"]: run_assertions(t) for t in traces}
        bundle["judge"][v] = {}
        for jv in JUDGE_PROMPTS:
            run = load_run(v, jv, provider, d)
            if run:
                bundle["judge"][v][jv] = {tid: {"critique": r["critique"], "verdict": r["verdict"]}
                                          for tid, r in run["results"].items()}
    return bundle


def write_outputs(provider: str = "ollama", d: Path | None = None, web_dir: Path | None = None) -> tuple[Path, Path]:
    d = d or data_dir()
    rep = build_report(provider, d)
    rp = d / "report.json"
    rp.write_text(json.dumps(rep, indent=2), encoding="utf-8")
    web = web_dir or ROOT / "web" / "public" / "data"
    web.mkdir(parents=True, exist_ok=True)
    bp = web / "bundle.json"
    bp.write_text(json.dumps(build_bundle(provider, d), ensure_ascii=False), encoding="utf-8")
    return rp, bp
