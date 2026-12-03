"""Run the review API (#52) with the dashboard mounted at /ui, on the runner's ledger. Run: python -m amber_lens.ui.serve"""

from __future__ import annotations

import uvicorn

from amber_lens.api.app import create_app
from amber_lens.sitepr import Ledger, MockRecordStore, SitePRService
from amber_lens.ui.runner import OUT


def build_app(out=OUT):
    out.mkdir(parents=True, exist_ok=True)  # the dashboard starts empty before the runner has ever run
    service = SitePRService(Ledger(out / "ledger.db"), MockRecordStore(out / "store.db"))
    return create_app(service, out / "verdicts.json")


if __name__ == "__main__":
    uvicorn.run(build_app(), host="127.0.0.1", port=8000)
