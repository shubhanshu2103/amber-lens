"""The review dashboard at /ui, plus read-only data it needs that the review API (#52) does not serve yet.

Everything under /ui/data is GET only and reads saved state: the verdicts the runner saved, the Site PR ledger and the
photos behind them. Every change goes through the API's Site PR endpoints. Mount next to the API:
    app.include_router(create_ui_router(service))
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse, HTMLResponse, Response

from amber_lens.perception.capture import CAPTURE_DIR
from amber_lens.perception.dataset import DatasetError, ensure_not_heldout
from amber_lens.sitepr import SitePRService
from amber_lens.ui.runner import DATA, OUT, ROOT, TUNING

STATIC = Path(__file__).with_name("static")
# name -> (fixed path, media type), built once here so no request value ever reaches a path
ASSETS = {name: (STATIC / name, kind) for name, kind in {
    **dict.fromkeys(("api.js", "app.js", "charts.js", "pages.js", "util.js"), "text/javascript"),
    "styles.css": "text/css",
}.items()}
PHOTO_ROOTS = (TUNING.resolve(), CAPTURE_DIR.resolve())
RECORD_TABLES = ("rooms", "schedule", "po_lines", "deliveries")


def load_verdicts(path: Path) -> list[dict]:
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else []


def photo_for(observation_id: str, verdicts: list[dict]) -> Path:
    """The saved photo of an observation, only from the tuning photos or the capture folder."""
    rel = next((v["observation"]["photo_path"] for v in verdicts
                if v["observation"]["observation_id"] == observation_id), None)
    if rel is None:
        raise HTTPException(status_code=404, detail="unknown observation")
    try:
        ensure_not_heldout(Path(rel))  # checked on the saved text, before the path is resolved or touched
    except DatasetError as e:
        raise HTTPException(status_code=403, detail="photo not served") from e
    path = (ROOT / rel).resolve()
    if not any(path.is_relative_to(r) for r in PHOTO_ROOTS) or not path.is_file():
        raise HTTPException(status_code=403, detail="photo not served")
    return path


def create_ui_router(service: SitePRService, verdicts_path: Path = OUT / "verdicts.json") -> APIRouter:
    router = APIRouter(prefix="/ui")

    @router.get("", response_class=HTMLResponse)
    def page() -> str:
        return (STATIC / "index.html").read_text(encoding="utf-8")

    @router.get("/static/{name}")
    def asset(name: str) -> Response:
        found = ASSETS.get(name)
        if found is None:
            raise HTTPException(status_code=404, detail="no such file")
        path, kind = found
        return Response(path.read_bytes(), media_type=kind)

    @router.get("/data/verdicts")
    def verdicts() -> list[dict]:
        return load_verdicts(verdicts_path)

    @router.get("/data/site-prs/{site_pr_id}/events")
    def events(site_pr_id: str) -> list[dict]:
        return [e.model_dump(mode="json") for e in service.ledger.events(site_pr_id)]

    @router.get("/data/events")
    def all_events() -> list[dict]:
        return [e.model_dump(mode="json") for i in service.ledger.site_pr_ids() for e in service.ledger.events(i)]

    @router.get("/data/records/{table}")
    def records(table: str) -> list[dict]:
        if table not in RECORD_TABLES:
            raise HTTPException(status_code=404, detail="no such table")
        with open(DATA / "records" / f"{table}.csv", newline="", encoding="utf-8") as f:
            return list(csv.DictReader(f))

    @router.get("/data/photos/{observation_id}")
    def photo(observation_id: str) -> FileResponse:
        return FileResponse(photo_for(observation_id, load_verdicts(verdicts_path)))

    return router
