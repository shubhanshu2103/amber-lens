# Review dashboard (#29)

The project manager's page. Overview: Site PRs waiting, checks run, verified write-backs and checks sent to a person,
the Site PR lifecycle, the Verdicts and Reader trust donuts, the decision table and recent activity. Each Site PR opens
with its evidence, what will change, the self-check, the decision and the history from the ledger. Pages: Site PRs,
Checks, Deliveries, Rooms and Ledger. Every number is counted from the loaded data; the date range filters it. One static page (`static/`: plain HTML, CSS and JS,
no build step, no CDN) served at `/ui`.

## Run

```bash
python -m amber_lens.ui.runner   # checks the tuning photos against data/records, saves verdicts and Site PRs
python -m amber_lens.ui.serve    # the review API (#52) with the dashboard at http://127.0.0.1:8000/ui
```

The runner uses the tuning photos, the reader with its on-disk vision cache, the Project Alpha records in
`data/records/`, the real checks and the real Site PR ledger. It never touches `data/photos/heldout/`. Planted
problems are synthetic and labelled in the saved data and on screen: one photo scanned in the wrong room, and two
delivery tickets drawn into `captures/synthetic/`, one scanned twice so its second claim is withdrawn by the
self-check. Output goes to `.cache/review/` (gitignored); rerun the runner to reset the queue.

## Data

All URLs live in `static/api.js`. Approve and reject go through the API's Site PR endpoints (#52). The API has no
verdict, ledger, record or photo reads yet, so `router.py` serves them under `/ui/data/*`: GET only, reading saved state. A
photo is served by `observation_id` only, looked up in the saved verdicts, and only from the tuning photos or the
capture folder. The API now has the write endpoint (#28), so `api.js` points at it; the verdict, ledger, record and
photo reads still live under `/ui/data/*`.

"Approve and write" approves through the API, then calls `POST /site-prs/{id}/write`, which writes once and reads the
change back. A read-back mismatch returns 409, the Site PR is reopened, and the page shows the reason.

The API mounts the dashboard itself: `create_app(service, verdicts_path)` includes `create_ui_router`.

## Hosted demo and live scan

`demo.py` builds the app that runs on Render: the dashboard on a saved run (`demo/snapshot`, made by
`deploy/make_snapshot.py`) copied to a throwaway folder on every start. `live.py` adds `POST /live/scan` and the `/live`
page: a photo is read, checked and added to the dashboard. It is off without `AMBER_ACCESS_CODE`, needs that code on
every scan, and is capped per hour (`AMBER_SCAN_LIMIT`). Only nameplates and delivery tickets are accepted. See
[deploy/README.md](../../../deploy/README.md).
