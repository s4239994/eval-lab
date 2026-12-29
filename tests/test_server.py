from fastapi.testclient import TestClient

from evallab import labels as L
from evallab.dataset import generate
from evallab.providers import FakeProvider


def test_label_roundtrip(tmp_path, monkeypatch):
    monkeypatch.setenv("EVAL_LAB_DATA", str(tmp_path))
    generate(FakeProvider(), "v1", limit=3, d=tmp_path, log=lambda *_: None)
    from evallab.server import app

    c = TestClient(app)
    assert c.get("/api/health").json()["mode"] == "api"
    tid = c.get("/api/bundle").json()["traces"]["v1"][0]["id"]
    r = c.put("/api/categories", json=[{"id": "x", "name": "X"}])
    assert r.status_code == 200
    r = c.post("/api/label", json={"version": "v1", "trace_id": tid, "verdict": "fail", "note": "meh", "categories": ["x"]})
    assert r.status_code == 200
    saved = L.load(tmp_path)["labels"]["v1"][tid]
    assert saved["verdict"] == "fail" and saved["categories"] == ["x"]
    assert c.post("/api/label", json={"version": "v1", "trace_id": tid, "verdict": "maybe"}).status_code == 400
    # deleting a category strips it from labels
    c.put("/api/categories", json=[])
    assert L.load(tmp_path)["labels"]["v1"][tid]["categories"] == []
    assert c.get("/api/report").json()["versions"]["v1"]["n_labeled"] == 1
