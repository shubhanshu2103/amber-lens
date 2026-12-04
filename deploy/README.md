# Public demo on Render

The hosted app is the review dashboard on a saved run (`/ui`), plus live scanning of real photos (`/live`).

- **State is throwaway.** Each start copies `demo/snapshot` into a fresh folder, so approvals, scans and uploaded photos
  disappear on restart (and the free plan restarts after idle). Nothing writes to the real records.
- **Live scanning is gated.** `POST /live/scan` needs the `AMBER_ACCESS_CODE` and is capped at `AMBER_SCAN_LIMIT` scans an
  hour, because it spends the server's Groq key. With no code set it is off. Only nameplates and delivery tickets are checked.
- **Photos of people are refused** by the on-server face check and the "no people" tick, as on the laptop. Uploads are sent to
  Groq for reading, so tell testers.
- The dashboard's approve and write buttons are open (no login): the data is synthetic or a test upload, and the store is a mock.

## Steps (you do the sign-in)
1. Push this branch's changes to `main` (merge the PR).
2. Render dashboard: **New + > Blueprint**, pick `shubhanshu2103/amber-lens`, branch `main`. It reads `render.yaml`.
3. When asked for `GROQ_API_KEY`, paste the key there (Render keeps it as a secret).
4. After the first deploy, open the service's **Environment** tab and copy `AMBER_ACCESS_CODE`.
5. Check: `https://<name>.onrender.com/ui` shows the dashboard; `/live` is the scan page (type the access code to scan).

## Refresh the starting data
After changing the reader or records, run `python deploy/make_snapshot.py` (uses the saved reads, or a key) and commit `demo/snapshot`.
