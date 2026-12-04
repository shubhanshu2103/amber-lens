# Public demo on Render

The hosted app is the review dashboard on a saved run (`/ui`), plus live scanning of real photos (`/live`).

- **State is throwaway.** Each start copies `demo/snapshot` into a fresh folder, so approvals, scans and uploaded photos
  disappear on restart (and the free plan restarts after idle). Nothing writes to the real records.
- **Live scanning is gated.** `POST /live/scan` needs the `AMBER_ACCESS_CODE` and is capped at `AMBER_SCAN_LIMIT` scans an
  hour, because it spends the server's Groq key. With no code set it is off. Only nameplates and delivery tickets are checked.
- **Photos of people are refused** by the on-server face check and the "no people" tick, as on the laptop. Uploads are sent to
  Groq for reading, so tell testers.
- The dashboard's approve and write buttons are open (no login): the data is synthetic or a test upload, and the store is a mock.

## Where it runs

https://amber-lens.onrender.com (service `amber-lens` on Render's free plan, built from `main` by the blueprint in
`render.yaml`). `/ui` is the dashboard, `/live` the scan page, `/docs` the API docs.

## Set it up again (you do the sign-in)
1. Render dashboard: **New + > Blueprint**, pick `shubhanshu2103/amber-lens`, branch `main`. It reads `render.yaml`.
2. When asked for `GROQ_API_KEY`, paste the key there (Render keeps it as a secret; it never goes in git).
3. After the first deploy, open the service's **Environment** tab and copy `AMBER_ACCESS_CODE` (Render generated it).
   Give it only to people who should scan.
4. Check: `/ui` shows the dashboard, `/live` is the scan page, and a scan without the code is refused (HTTP 401).

## Things that went wrong once, so they don't again
- **The start command is a plain command with no `sh -c "..."` wrapper.** Render took the quoted string as one program
  name and the container exited with status 127 ("not found"). `render.yaml` has the working form and port 10000.
- **Free plan:** about 512 MB of memory and it sleeps when idle (the first request after that takes about a minute).
  If a scan runs out of memory, move the service to the Starter plan.
- **The Groq key's daily token budget is shared** with anything else using the same key, so do not run long evals on it
  while the demo is being judged.

## Refresh the starting data
After changing the reader or records, run `python deploy/make_snapshot.py` (uses the saved reads, or a key) and commit `demo/snapshot`.
