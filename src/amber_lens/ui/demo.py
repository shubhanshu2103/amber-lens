"""The hosted demo: the dashboard on a saved run, plus live scanning behind an access code.

    uvicorn --factory amber_lens.ui.demo:build_app --host 0.0.0.0 --port $PORT

State is throwaway on purpose. Each start copies the snapshot in demo/snapshot (made by deploy/make_snapshot.py from
the runner) into a fresh folder, so approvals and scans made on the live page vanish on restart. Nothing here writes
to the real records. Environment:
    GROQ_API_KEY         the vision key the live scan spends (never in git)
    AMBER_ACCESS_CODE    the code a scan must send; with none set, scanning is off and the dashboard is read-only data
    AMBER_SCAN_LIMIT     scans per hour, default 20
"""

from __future__ import annotations

import os
import shutil
import tempfile
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import RedirectResponse

from amber_lens.api.app import create_app
from amber_lens.records.store import RecordStore
from amber_lens.sitepr import Ledger, MockRecordStore, SitePRService
from amber_lens.ui.live import DEFAULT_LIMIT_PER_HOUR, create_live_router
from amber_lens.ui.runner import DATA, ROOT, TICKETS, draw_ticket

SNAPSHOT = ROOT / "demo" / "snapshot"
FILES = ("verdicts.json", "ledger.db", "store.db")


def build_app(snapshot: Path = SNAPSHOT, out: Path | None = None) -> FastAPI:
    out = out or Path(tempfile.mkdtemp(prefix="amber-demo-"))
    for name in FILES:
        shutil.copy(snapshot / name, out / name)
    for ticket_id, (po, lines) in TICKETS.items():  # the planted tickets' images are not in git; draw them again
        draw_ticket(ticket_id, po, lines)
    service = SitePRService(Ledger(out / "ledger.db"), MockRecordStore(out / "store.db"))
    app = create_app(service, out / "verdicts.json")
    limit = int(os.environ.get("AMBER_SCAN_LIMIT") or DEFAULT_LIMIT_PER_HOUR)
    app.include_router(create_live_router(
        service, lambda: RecordStore.from_csv_dir(DATA / "records"), out / "verdicts.json",
        access_code=os.environ.get("AMBER_ACCESS_CODE") or None, limit_per_hour=limit))

    @app.get("/", include_in_schema=False)
    def home() -> RedirectResponse:
        return RedirectResponse("/ui")

    return app
