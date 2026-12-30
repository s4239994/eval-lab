"""End-to-end on the fake provider: generate -> label -> judge -> report."""

import json

from evallab import labels as L
from evallab.cli import main
from evallab.dataset import build_inputs, generate, load_traces
from evallab.providers import FakeProvider
from evallab.report import build_bundle, build_report, write_outputs
from evallab.seeds import SNIPPETS


def test_inputs_cover_every_tuple():
    rows = build_inputs()
    assert len(rows) == 72
    assert len({(r["persona"], r["scenario"], r["difficulty"]) for r in rows}) == 72
    assert {r["split"] for r in rows} == {"train", "dev", "test"}
    assert len({r["id"] for r in rows}) == 72


def test_snippets_are_well_formed():
    ids = [s["id"] for s in SNIPPETS]
    assert len(ids) == len(set(ids))
    for s in SNIPPETS:
        assert s["error_token"].lower() in s["error"].lower(), s["id"]
        assert s["key_terms"] and s["root_cause"]


def test_full_pipeline(tmp_path, monkeypatch):
    monkeypatch.setenv("EVAL_LAB_DATA", str(tmp_path))
    traces = generate(FakeProvider(), "v1", limit=20, d=tmp_path, log=lambda *_: None)
    assert len(traces) == 20 and load_traces("v1", tmp_path) == traces

    data = L.load(tmp_path)
    data["categories"] = [{"id": "generic-fix", "name": "Generic fix", "description": ""}]
    for t in traces:
        ok = "`" in t["output"]
        L.set_label(data, "v1", t["id"], "pass" if ok else "fail", "note", [] if ok else ["generic-fix"])
    L.save(data, tmp_path)
    assert L.category_counts(L.load(tmp_path), "v1")["generic-fix"] > 0

    main(["judge", "--provider", "fake", "--judge", "all", "--split", "all"])
    rep = build_report("fake", tmp_path)
    v1 = rep["versions"]["v1"]
    assert v1["n_labeled"] == 20
    hist = rep["alignment"]["history"]
    assert [h["version"] for h in hist] == ["j1", "j2", "j3", "j4"]
    # fake judge uses the same rule as our fake labels -> perfect agreement
    for h in hist:
        for m in h["splits"].values():
            assert m["agreement"] == 1.0
    assert "corrected_pass_rate" in v1["judge"]

    b = build_bundle("fake", tmp_path)
    assert set(b["judge"]["v1"]) == {"j1", "j2", "j3", "j4"}
    rp, bp = write_outputs("fake", tmp_path, web_dir=tmp_path / "web")
    assert json.loads(bp.read_text(encoding="utf-8"))["report"]["versions"]["v1"]["n_traces"] == 20
