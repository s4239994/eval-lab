"""eval-lab command line: generate | judge | align | report | serve."""

from __future__ import annotations

import argparse
import sys

from . import labels as labels_mod
from .dataset import generate, load_traces
from .judge import JUDGE_PROMPTS, run_judge
from .providers import get_provider


def _pct(x: float | None) -> str:
    return "  -  " if x is None else f"{x * 100:5.1f}%"


def cmd_generate(a) -> None:
    prov = get_provider(a.provider, a.model)
    traces = generate(prov, a.version, limit=a.limit)
    print(f"{len(traces)} traces in data/traces_{a.version}.jsonl")


def cmd_judge(a) -> None:
    prov = get_provider(a.provider, a.model)
    traces = load_traces(a.traces)
    if not traces:
        sys.exit(f"no traces for {a.traces}; run `eval-lab generate --version {a.traces}` first")
    splits = set(a.split.split(",")) if a.split != "all" else {"train", "dev", "test"}
    todo = [t for t in traces if t["split"] in splits]
    lab = labels_mod.load()
    train = [t for t in load_traces("v1") if t["split"] == "train"]
    versions = list(JUDGE_PROMPTS) if a.judge == "all" else [a.judge]
    for jv in versions:
        run_judge(prov, todo, jv, a.traces, train_traces=train, labels_v=lab["labels"].get("v1", {}))


def cmd_align(a) -> None:
    from .report import alignment

    traces = load_traces("v1")
    human = labels_mod.verdicts(labels_mod.load(), "v1")
    if not human:
        sys.exit("no human labels yet - label some traces in the UI first")
    al = alignment(traces, human, a.provider or "ollama")
    print(f"{'judge':6} {'split':5} {'n':>3} {'TPR':>7} {'TNR':>7} {'agree':>7} {'kappa':>6}  note")
    for h in al["history"]:
        for split, m in h["splits"].items():
            k = "  -  " if m["kappa"] is None else f"{m['kappa']:6.2f}"
            print(f"{h['version']:6} {split:5} {m['n']:3d} {_pct(m['tpr'])} {_pct(m['tnr'])} {_pct(m['agreement'])} {k}  {h['note'][:60]}")


def cmd_report(a) -> None:
    from .report import write_outputs

    rp, bp = write_outputs(a.provider or "ollama")
    print(f"wrote {rp}\nwrote {bp}")


def cmd_serve(a) -> None:
    import uvicorn

    uvicorn.run("evallab.server:app", host=a.host, port=a.port, reload=False)


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(prog="eval-lab", description="Look at your data, then measure it.")
    sub = p.add_subparsers(dest="cmd", required=True)

    def prov(sp):
        sp.add_argument("--provider", default=None, help="ollama (default) | anthropic | fake")
        sp.add_argument("--model", default=None)

    g = sub.add_parser("generate", help="run the app over the synthetic inputs and store traces")
    g.add_argument("--version", default="v1", help="app prompt version (v1, v2)")
    g.add_argument("--limit", type=int, default=None)
    prov(g)
    g.set_defaults(fn=cmd_generate)

    j = sub.add_parser("judge", help="run an LLM judge (critique then verdict) over traces")
    j.add_argument("--judge", default="j3", help="j1 | j2 | j3 | all")
    j.add_argument("--traces", default="v1")
    j.add_argument("--split", default="dev,test", help="comma list of train,dev,test or 'all'")
    prov(j)
    j.set_defaults(fn=cmd_judge)

    al = sub.add_parser("align", help="judge vs human: confusion, TPR, TNR, agreement per judge version")
    al.add_argument("--provider", default=None)
    al.set_defaults(fn=cmd_align)

    r = sub.add_parser("report", help="build data/report.json and the static demo bundle")
    r.add_argument("--provider", default=None)
    r.set_defaults(fn=cmd_report)

    s = sub.add_parser("serve", help="FastAPI backend + built UI")
    s.add_argument("--host", default="127.0.0.1")
    s.add_argument("--port", type=int, default=8765)
    s.set_defaults(fn=cmd_serve)

    a = p.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
