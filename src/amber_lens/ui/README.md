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
capture folder. When the API gets these reads (#28), change the URLs in `api.js`.

"Approve and write" approves through the API; until `POST /site-prs/{id}/write` exists, the Site PR shows "Approved,
waiting to be written".

To mount in the API: `app.include_router(create_ui_router(service))`, as `serve.py` does.
