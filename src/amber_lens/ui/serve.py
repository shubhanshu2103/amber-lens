"""Run the review API (#52) with the dashboard mounted at /ui, on the runner's ledger. Run: python -m amber_lens.ui.serve"""

from __future__ import annotations

import uvicorn

from amber_lens.api.app import create_app
from amber_lens.sitepr import Ledger, MockRecordStore, SitePRService
from amber_lens.ui.router import create_ui_router
from amber_lens.ui.runner import OUT


def build_app(out=OUT):
    out.mkdir(parents=True, exist_ok=True)  # the dashboard starts empty before the runner has ever run
    service = SitePRService(Ledger(out / "ledger.db"), MockRecordStore(out / "store.db"))
    app = create_app(service)
    app.include_router(create_ui_router(service, out / "verdicts.json"))
    return app


if __name__ == "__main__":
    uvicorn.run(build_app(), host="127.0.0.1", port=8000)
