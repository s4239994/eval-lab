"""FastAPI backend: serves the bundle, saves labels to data/labels.json, serves the built UI."""

from __future__ import annotations

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from . import labels as labels_mod
from .paths import ROOT
from .report import build_bundle, build_report

app = FastAPI(title="eval-lab")
DIST = ROOT / "web" / "dist"


class LabelIn(BaseModel):
    version: str
    trace_id: str
    verdict: str | None = None
    note: str | None = None
    categories: list[str] | None = None


class Category(BaseModel):
    id: str
    name: str
    description: str = ""


@app.get("/api/health")
def health() -> dict:
    return {"ok": True, "mode": "api"}


@app.get("/api/bundle")
def bundle() -> dict:
    return build_bundle()


@app.get("/api/report")
def report() -> dict:
    return build_report()


@app.post("/api/label")
def post_label(body: LabelIn) -> dict:
    data = labels_mod.load()
    try:
        entry = labels_mod.set_label(data, body.version, body.trace_id, body.verdict, body.note, body.categories)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e
    labels_mod.save(data)
    return entry


@app.put("/api/categories")
def put_categories(cats: list[Category]) -> list[dict]:
    data = labels_mod.load()
    data["categories"] = [c.model_dump() for c in cats]
    known = {c.id for c in cats}
    for per_version in data["labels"].values():
        for e in per_version.values():
            e["categories"] = [c for c in e.get("categories", []) if c in known]
    labels_mod.save(data)
    return data["categories"]


if DIST.exists():
    app.mount("/assets", StaticFiles(directory=DIST / "assets"), name="assets")

    @app.get("/{path:path}")
    def spa(path: str):
        f = DIST / path
        if path and f.is_file():
            return FileResponse(f)
        return FileResponse(DIST / "index.html")
