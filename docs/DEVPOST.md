# Devpost submission (#36)

Paste-ready text for the Devpost form. Numbers come from `docs/EVAL_TUNING.md` (tuning set) and `docs/RESULTS.md` (the
single held-out run), copied as they are. What is still missing before you submit (video link, deck link, screenshot) is
listed in `docs/SUBMISSION_CHECKLIST.md`.

## Form fields

- **Track:** 02, Contextual Intelligence
- **Problem we chose:** "Is this the right thing, in the right place?", closed through to "What should happen next?"
- **Division:** Students
- **Repo:** https://github.com/shubhanshu2103/amber-lens (public, MIT licence for the code)
- **Try it:** https://amber-lens.onrender.com/ui (live dashboard on a saved run; the free host sleeps when idle, so the
  first load can take about a minute). Scanning a new photo at `/live` needs an access code: give it to judges in the
  Devpost "testing instructions" field, not in this repo.
- **Video (<= 5 min):** _add the link here once it is recorded (#34); script in `docs/pitch/demo_script.md`_
- **Deck:** _add the link here once the slides are made (#35); outline in `docs/pitch/deck_outline.md`_
- **Team (name, affiliation):**
  - Shubhanshu Dubey, Newton School of Technology, ADYPU Pune
  - Vrushali Nanavati, BS in Data Science and Applications, IIT Madras
  - Koushik Mishra, BS in Data Science and Applications, IIT Madras
  - Vikas, BS in Data Science and Applications, IIT Madras

## Tagline

Phone-camera checks on a construction site that end in a reviewable Site PR, not a guess.

## Inspiration

On a data center build, hundreds of small checks happen every day from memory and phone calls: is this the motor we
approved, is it in the right room, did the whole delivery arrive? The answer is already in the project's records (POs,
approved submittals, the equipment schedule), but nobody on site can reach it in the ten seconds they have. A wrong
motor lifted into place costs days. A short delivery signed for costs money.

## What it does

Point a phone at a nameplate, a crate label or a delivery ticket, scan the room tag, and Amber Lens answers with one of
six verdicts, each with its evidence:

- **GO**: item, room and approval all match, and every check cites its source
- **HOLD**: right item, wrong place, or not approved
- **DEVIATES**: the nameplate differs from the approved submittal (for example a different voltage)
- **SHORT / OVER**: the delivery count differs from what the PO line still expects
- **CANT_MATCH**: not enough evidence, so it goes to a person

Every mismatch becomes a **Site PR**: a proposed change to the records with the photo crops, the PO line and the schedule
impact ("Feeds schedule activity ACT-1020; 6 days float"). The system drafts it and self-checks it against open Site PRs
(and recent sightings), withdrawing duplicates. A project manager approves it. It is then written once, under an
idempotency key, and verified by reading it back. If the same problem comes back after approval, the Site PR reopens
instead of trusting the old fix.

## How we built it

- **Perception:** a vision model (Groq) reads the fields, and local OCR (RapidOCR + Tesseract) has to confirm the
  characters before a field counts as READ. Anything else is DISPUTED or UNREADABLE, and says why. Text that looks like
  an instruction is flagged and treated as data.
- **Records:** Project Alpha, 37 equipment models with POs, approved submittals, the equipment schedule, rooms and deliveries, in SQLite. Every lookup reports how it matched (exact, normalised, approved alias, fuzzy), and fuzzy never decides anything. The schedule also gives each non-GO verdict its impact line.
- **Verdicts:** deterministic rule code. The model only reads fields. Confidence comes from signals (reader agreement,
  match type, completeness, tag quality), never from the model's own number. Below 0.80 it goes to a person.
- **Site PRs:** an append-only SQLite ledger is the source of truth. Allowed state transitions are enforced, and a write
  can't happen without a person's approval.
- **Privacy:** no GPS and no names. Every photo is rebuilt from its pixels, so no EXIF or GPS metadata is kept.
  Captures carry only a device ID and a role. A face check (YuNet, best-effort) runs before any photo is saved or sent
  to the vision model, and a photo with a face is rejected.
- **Surfaces:** a capture page for the phone, a review dashboard for the project manager ("Approve and write" calls the
  API, which writes once and reads the change back), a REST API, and an MCP server with six tools so Amber can call it.
  Approving through MCP is off by default; a person approves in the dashboard.
- **Hosted demo:** the dashboard and a live scan page run on Render. Live scanning is behind an access code and an hourly
  cap because it spends our vision-API quota, and the demo's state is a throwaway sandbox on a mock record store.

### Who built what

- **Shubhanshu Dubey:** the Site PR ledger and write-once/verify loop, the confidence rules and the three checks
  (pre-install, substitution, gate), self-check and reopen on recurrence, the eval harness and baseline, the hosted demo.
- **Vrushali Nanavati:** perception (capture page, reader with the OCR-must-confirm rule, injection flag, tickets and
  crate labels), the review dashboard, reader fixes from the eval, the demo script and deck outline.
- **Koushik Mishra:** the Project Alpha records and lookups, the sightings table and impact line, the review API and the
  write endpoint, the MCP server, one-command setup.
- **Vikas:** the public nameplate dataset, human-checked labels for all 45 photos, the frozen rules and the single
  held-out run.

## Results

Every photo is scored clean and with planted record problems (wrong room, wrong approved rating, unapproved submittal,
model off the schedule, no PO line, approved suffix). The nameplates are real; the project records are synthetic.

**Held-out set, run once on frozen rules** (`docs/RESULTS.md`): 15 photos never used while tuning, ours vs the baseline
(one multimodal model given the photo and the full records, no rules, no flag-not-guess).

| Metric | Ours | Baseline |
| --- | --- | --- |
| **Wrong GOs** | **0** of 142 | **18** of 142 |
| Clean GO, pre-install | 3 of 14 | 11 of 14 |
| Clean GO, substitution | 0 of 14 | 10 of 14 |
| Planted wrong ratings caught (DEVIATES) | 0 of 14 (3 to a person) | 4 of 14 (2 to a person) |

7 of the baseline's 18 are pending-submittal cases that its prompt may have worded too loosely; without them it is still
11 wrong GOs against our 0. The baseline's wrong GOs include a wrong-room item and 8 of 14 wrong ratings answered GO.

**Tuning set, our pipeline** (`docs/EVAL_TUNING.md`): 30 photos with human-checked labels.

- **0 wrong GOs** in 267 scored verdicts. Every miss was a safe "send to a person".
- GO on clean photos: pre-install 12 of 26, substitution 1 of 26. Most remaining misses are plates that print two rating
  sets (#61). Four photos are deliberately blurred or hard to read, and they correctly go to a person.
- Planted wrong ratings caught: 4 of 25. None slipped through as a GO; the rest went to a person.
- On clean photos the baseline (a partial run, limited by the free-tier quota) is correct more often, 37 of 50 against
  our 13, but it makes 5 wrong calls where we make 0.

We report counts, not rates. On this many photos, "0 wrong GOs" says the true rate is probably low, not that it is zero.
We abstain far more than the baseline: that is the trade we chose.

## Challenges

- Real nameplates print ratings in many shapes (two voltage sets for 50 and 60 Hz, delta and wye, decimal commas) and
  labels in several languages. Most of our misses come from refusing to guess on those, which is the trade we chose.
- Keeping the model out of the decision. It reads, the rules decide, and every GO must cite a source for every check.
- Making write-back safe: idempotency keys, crash recovery, read-back verification and reopen on recurrence.
- Measuring honestly with small sets and a free-tier quota. Our own first headline counted blurred photos as GOs until a
  review caught it, so we now score "acceptable abstention" separately and never count it as correct.

## Accomplishments we're proud of

- Zero wrong GOs on both the tuning set (267 verdicts) and the held-out set (142), including against planted problems,
  while the baseline had 18 on the held-out set.
- The loop from photo to verdict to Site PR to approval to a verified write-back runs end to end, in the dashboard and
  over the API, and survives a restart.
- A single held-out run on frozen rules, committed as it came out, with no re-runs.
- A live demo anyone can open, with a gated way to scan a new photo.

## What we learned

- **The rules make it safe, not a bigger model.** Given the same model, photos and records, the baseline answered GO on
  18 of 142 held-out cases it should not have. The deterministic checks, the OCR-must-confirm rule and "flag, never
  guess" are what took that to zero.
- **Abstaining is cheap and a wrong GO is not**, so a result only means something next to coverage. We report GO
  coverage beside wrong GOs.
- **Review catches measurement mistakes, not just bugs.** Counting blurred photos as GOs made us look better than we
  were. Fixing the count, and filing the reader bugs the eval exposed (#60, #62), improved both the numbers and the code.
- **Free-tier limits shape the plan.** One baseline pass is about 185 calls, so the tuning-set baseline is partial and
  the held-out one was run once on purpose.

## What's next

- Read the plates that print two rating sets (#61). That is now the largest cause of misses.
- Real room QR scans on site instead of simulated ones (a typed tag is never trusted).
- Write approved Site PRs through Amber's own API instead of the mock record store.
- More photos and labels checked by more than one person.

## Honest limits

- The records are synthetic (Project Alpha), and the room scans in the eval are simulated.
- Labels were read off the photos by a model first, then checked by one person (#67).
- A GO means "this model, in this room, approved", not "this exact serial-numbered unit".
- The hosted demo is a sandbox: its state resets, its approve and write buttons have no login, and it writes to a mock
  record store.

## Built with

Python, Pydantic, FastAPI, SQLite, RapidOCR, Tesseract, OpenCV (YuNet face check), Groq (`qwen/qwen3.8-27b`), the MCP
Python SDK, Docker, Render, GitHub Actions.
