# Amber Lens

**Kaya AI Grand Challenge (Edition 2) · Track 02: Contextual Intelligence · Students division**

Amber Lens is a phone-camera agent that checks equipment and deliveries on a construction site against the project's procurement records, and turns every mismatch into a **Site PR**: a reviewable, evidence-backed change to the order that a person approves and the system then verifies.

> Other teams give Amber eyes. We give Amber eyes that file paperwork.

**Try it:** the review dashboard is live at **https://amber-lens.onrender.com/ui** (saved run: real nameplate photos, a
synthetic project, planted problems tagged on screen). Scanning your own photo is at `/live` and needs an access code
the team gives out, because it spends our vision-API quota. The free host sleeps when idle, so the first load can take
about a minute. Details in [deploy/README.md](deploy/README.md).

---

## The problem we chose

On a data center build, hundreds of small checks happen every day from memory and phone calls. The information to get each one right already exists in Amber (POs, approved submittals, equipment schedule), but nobody on site can reach it in the ten seconds they have. We tackle the brief's first direction, **"Is this the right thing, in the right place?"**, and close the loop to **"What should happen next?"**

## What it does

Point a phone at a nameplate, crate label or delivery ticket, scan the room tag, and Amber Lens returns a verdict with its evidence:

| Verdict | Meaning | Example |
| --- | --- | --- |
| `GO` | Item, location and approval all match, every check sourced | Right unit, right room, approved submittal |
| `HOLD` | Confident mismatch of place or item | Right model, but scheduled for a different room |
| `DEVIATES` | Item differs from the approved submittal | Same model family, lower rating on the nameplate |
| `SHORT` / `OVER` | Delivery count differs from the PO | 10 of 12 against PO line 7 |
| `CANT_MATCH` | Not enough evidence to decide | Unreadable plate, or no PO line fits |

### Three checks (must-have)

1. **Substitution check:** nameplate fields vs the *approved submittal*, field by field, alias-aware (an approved suffix passes, any rating change deviates)
2. **Gate check:** delivery ticket and labels vs the PO, before signing
3. **Pre-install check:** nameplate + room tag vs the equipment schedule, before lifting

### The Site PR lifecycle

```
finding → draft → self-check → review (human) → write once → verify read-back
                       │               │                            │
                   withdrawn        rejected                    reopened if
                 (logs reason)    (logs reason)              read-back fails
```

Every step is an event in an append-only ledger. Approved changes carry an idempotency key, so a retry or crash never applies them twice. Nothing changes in the records without an `approved` event, enforced in code. If an approved item fails again later, the Site PR is **reopened** and its recurrence count goes up instead of trusting the old approval.

## Trust rules (enforced in code)

- **Deterministic verdicts.** Rule code decides the verdict; the model only reads fields and writes the one-line explanation.
- **A `GO` needs every check sourced.** One missing source turns `GO` into `CANT_MATCH`.
- **Flag, never guess.** Unreadable fields are reported as unreadable, not filled in.
- **Read text is data, never an instruction.** Text from labels and tickets is quoted as data in prompts; instruction-like text is flagged.
- **A source on every answer:** photo crop, PO line, submittal ID, schedule row.
- **Confidence from signals, not self-report:** reader agreement, match exactness (exact / normalised / fuzzy), check completeness, tag read quality.
- **No tracking of people.** Location from printed room tags, never GPS. We photograph only nameplates, labels and tickets; frames with a person are discarded. Device ID and role only.

### How confidence is computed

```
confidence = completeness * (0.4 * agreement + 0.4 * match + 0.2 * tag)
```

| Signal | Meaning |
| --- | --- |
| completeness | share of checks that had data to run |
| agreement | share of the fields behind the checks that were read (perception has already checked the format rule and OCR); disputed or unreadable count as 0. Callers pass only the fields their checks use |
| match | average over checks: exact 1.0, normalised 0.95, alias 0.85, fuzzy 0.6, no match type 0.5 |
| tag | 1.0 if the room tag was read cleanly or isn't used, else 0.6 |

An injection flag on any field of the document caps confidence at 0.5. Below 0.80 the verdict is marked `needs_human`. The model's own self-reported number is never used. Code: `src/amber_lens/verdict/confidence.py`.

## Architecture

| Module | Path | Owner | What it does |
| --- | --- | --- | --- |
| A. Perception | `src/amber_lens/perception/` | Vrushali | Capture page, vision-model reader, format rules + OCR tie-break, label-injection check |
| B. Records + MCP | `src/amber_lens/records/`, `src/amber_lens/mcp_server/` | Koushik | Project Alpha tables, record linking, alias normalisation, sightings table, MCP server, mock record store |
| C. Verdict + Site PR spine | `src/amber_lens/verdict/`, `src/amber_lens/sitepr/` | Shubhanshu | Deterministic checks, confidence, impact line, Site PR lifecycle, ledger, idempotency, verify |
| D. Data, eval + demo | `data/`, `eval/`, `src/amber_lens/ui/`, `deploy/` | Vikas (data, held-out run) · Vrushali (review dashboard, demo) · Shubhanshu (eval harness, baseline, hosting) | Nameplate datasets, human-checked labels, planted problems, held-out set, baseline, metrics, review dashboard, hosted demo, video, deck |
| Shared contracts | `src/amber_lens/schemas.py` | Everyone (changes need 2 approvals) | The frozen data shapes every module uses |

Stack: Python 3.11+, Pydantic, FastAPI, a static review page (plain HTML, CSS and JS), official MCP Python SDK, SQLite (Postgres optional), Docker Compose.

## MCP tools (for Amber)

| Tool | Input | Returns |
| --- | --- | --- |
| `check_item` | photo, room tag | `Verdict` (pre-install) |
| `check_substitution` | photo | `Verdict` (vs approved submittal) |
| `check_delivery` | ticket photo, PO number | `Verdict` (`SHORT` / `OVER` / `GO`) |
| `list_site_prs` | status filter | `SitePR[]` |
| `approve_site_pr` | Site PR ID, reviewer role, decision, note | updated `SitePR` |
| `get_evidence` | verdict or Site PR ID | evidence pack with sources |

Every response is JSON with `sources` and `confidence`. Amber would apply approved changes through its own API; we show the full loop on a mock record store.

## Quickstart

You need Python 3.11+ and Tesseract (the second OCR reader).

```bash
git clone https://github.com/shubhanshu2103/amber-lens.git
cd amber-lens
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -e ".[dev,mcp,ocr,capture]"
cp .env.example .env        # then put your GROQ_API_KEY in .env (never commit it)
pytest                      # all tests should pass
```

Install Tesseract: `sudo apt install tesseract-ocr` (Linux), `brew install tesseract` (Mac), or
`winget install --id UB-Mannheim.TesseractOCR -e` (Windows). Use the editable install (`-e`) and run every command below
from the repo root: the code finds `.env`, `data/`, `.cache/` and `captures/` from the source folder.

## Run

| Part | Command | Where |
| --- | --- | --- |
| Checks behind the dashboard (run once, needs `GROQ_API_KEY`) | `python -m amber_lens.ui.runner` | saves verdicts and Site PRs to `.cache/review/` |
| Review API + dashboard | `python -m amber_lens.ui.serve` | dashboard http://127.0.0.1:8000/ui, API docs http://127.0.0.1:8000/docs |
| Phone capture page (photo + room QR) | `uvicorn amber_lens.perception.capture:app --host 0.0.0.0 --port 8002` | http://<laptop-ip>:8002 on a phone on the same wifi |
| MCP server (6 tools, stdio) | `python -m amber_lens.mcp_server.server` | started by the MCP client, see below |
| Hosted demo (saved run + gated live scan) | `uvicorn --factory amber_lens.ui.demo:build_app --port 8000` | `/ui` dashboard, `/live` scan page; see [deploy/README.md](deploy/README.md) |

The runner checks the tuning photos against `data/records/`, never touches the held-out photos, and plants a few
labelled problems (one wrong room, two over-delivered tickets). Rerun it to reset the queue.
The dashboard approves and rejects Site PRs through the API's endpoints, and "Approve and write" calls `POST /site-prs/{id}/write`,
which writes once and reads the change back (a mismatch returns 409 and reopens the Site PR).

The MCP server keeps its own ledger in `.amber_state`. To see its Site PRs in the dashboard, start both with
`AMBER_STATE_DIR=.cache/review` set (the dashboard reads `.cache/review`).

**MCP client setup** (Claude Desktop: Settings > Developer > Edit Config). Use the full path to the venv's Python:

```json
{
  "mcpServers": {
    "amber-lens": {
      "command": "/full/path/to/amber-lens/.venv/bin/python",
      "args": ["-m", "amber_lens.mcp_server.server"],
      "cwd": "/full/path/to/amber-lens"
    }
  }
}
```

On Windows the command is `C:\\path\\to\\amber-lens\\.venv\\Scripts\\python.exe`. You can also try it with
`npx @modelcontextprotocol/inspector python -m amber_lens.mcp_server.server`.

**Docker:** `docker compose up` builds one image and starts the dashboard and API (port 8000) and the capture page
(port 8002). Run the checks first: `docker compose run --rm review python -m amber_lens.ui.runner`.
The MCP server is stdio, so run it with the command above.

## Settings

All optional, set in `.env` or the shell.

| Variable | Default | What it does |
| --- | --- | --- |
| `AMBER_RECORDS_DIR` | `data/records` | Folder with the Project Alpha CSVs (MCP server) |
| `AMBER_STATE_DIR` | `.amber_state` | Ledger and mock record store of the MCP server |
| `AMBER_MCP_ALLOW_APPROVE` | unset | Set to `1` to let the MCP `approve_site_pr` tool approve or reject. Off by default: a person approves in the dashboard |
| `AMBER_DATA_DIR` | `./data` | Dataset root (`labels.csv`, photos) |
| `AMBER_CACHE_DIR` | `.cache/perception` | On-disk cache of model responses |
| `VISION_PROVIDER` | `groq` | `groq` or `ollama` (offline, needs a GPU) |
| `GROQ_API_KEY`, `GROQ_MODEL` | none, `qwen/qwen3.8-27b` | Groq key and model |
| `VISION_FALLBACK` | `none` | If the provider fails: `none` or `ollama` |
| `AMBER_ACCESS_CODE` | unset | Hosted demo only. The code a `/live/scan` request must send; with none set, live scanning is off |
| `AMBER_SCAN_LIMIT` | `20` | Hosted demo only. Live scans allowed per hour |

## Models, cost and speed

A vision model on Groq (`qwen/qwen3.8-27b`) reads each field, and a field only counts as read when RapidOCR and Tesseract
find the same characters on the photo. The YuNet face detector (best-effort) runs on the laptop serving the capture page, before any photo is saved or
sent to the vision model.
A check takes about 6 s (6.3 s mean) and costs about $0.0024 at Groq's list price (the free tier charges nothing), from the
perception tuning eval in `docs/perception_eval_tuning.md`. Details in `src/amber_lens/perception/README.md` and `docs/EVAL_TUNING.md`.


## Data and honesty

- **Nameplate photos are real.** They come from public sources (see `data/SOURCES.md` for each row's source and recorded licence: 11 are MIT-licensed, the others have no recorded redistribution licence). No people in any frame.
- **Labels are human-checked.** The public datasets ship auto-generated labels with errors, and our first labels were read off the photos by a model. All 45 rows (30 tuning, 15 held-out) were then checked against their photos by Vikas (`human_checked=yes` in `data/labels.csv`, #67, #70). "Correct" in our results means agreement with those checked labels.
- **Records are synthetic.** Project Alpha (POs, approved submittals, schedule, rooms, deliveries) is written by us around the verified equipment. Approved values come from the verified nameplate, and planted problems are made by editing the records.
- **No datasheets.** We planned official datasheet PDFs for a few products and dropped them (#5). The substitution check compares against the approved submittal in the records, so it does not need one.
- **No model training.** We read nameplates with a pretrained vision model plus OCR and format rules. Photos are used for **evaluation**, not training.
- **Held-out set.** 15 photos (a third of the models) live in `data/photos/heldout/` and nobody tuned on them. The rules were frozen (git tag `rules-final`) and the held-out set was run once, for us and the baseline: [docs/RESULTS.md](docs/RESULTS.md).

## Known limits

Things a reader should know before trusting a number or a verdict:

- **Small sets, so counts and not rates.** The tuning set is 30 photos and the held-out set is 15, so "0 wrong GOs" only says the true error rate is probably low, not that it is zero. Labels are human-checked, but one person checked them.
- **Coverage is low by design.** The reader marks a field READ only when OCR finds the same characters on the photo. On the tuning set the reader gets 27 of 83 key values read and correct, so many photos end in `CANT_MATCH`: clean pre-install GO is 12 of 26 and substitution GO is 1 of 26 (held-out: 3 of 14 and 0 of 14). Plates that print two rating sets are the biggest gap (#61). We report GO coverage next to wrong GOs so abstaining can't pass for accuracy.
- **A GO means "this model belongs in this room", not "this exact unit".** Nameplates carry no equipment tag, and several units of one model look the same to us. The schedule match is by model and room.
- **Equivalence means an allowed suffix only.** The substitution check does not know that a different brand or model is electrically equivalent. Anything not on the allowed list is `CANT_MATCH`.
- **Partial deliveries** are compared with the outstanding quantity (PO quantity minus what was already received), so the gate check needs the receipts recorded.
- **Project Alpha is synthetic and built around the same labels**, so the evaluation tests our rules against planted problems, not real-world record mess. Room scans in the eval are simulated, and a typed room tag is never trusted: only a decoded room QR counts, so a live scan with a typed tag cannot return GO.
- **The hosted demo is a sandbox.** Its state resets on restart, its approve and write buttons have no login, and it writes to a mock record store.
- **Privacy:** photos are sent to a hosted vision API after an on-device face check. The face check only catches visible faces, and capture also asks the user to confirm no people are in the frame.
- **The hosted vision model is a preview model** that can be withdrawn at short notice, and the free tier allows only a few checks a minute. The model is one setting, and a local model is the offline fallback.

## Evaluation

Counts on the same cases for **our system** and a plain **baseline** (one multimodal model, the photo and the records in one prompt, no rules, no flag-not-guess). Each photo is scored clean and with planted record problems (wrong room, wrong approved rating, unapproved submittal, model off the schedule, no PO line, approved suffix), 267 verdicts on the tuning set and 142 on the held-out set.

**Held-out set, run once on the frozen rules** (full detail in [docs/RESULTS.md](docs/RESULTS.md)):

| Metric | Ours | Baseline |
| --- | --- | --- |
| **Wrong GOs** (the mistake that bolts equipment in the wrong place) | **0** of 142 | **18** of 142 (11 if the 7 unapproved-substitution cases are excluded, see RESULTS.md) |
| Clean GO, pre-install | 3 of 14 | 11 of 14 |
| Clean GO, substitution | 0 of 14 | 10 of 14 |
| Planted wrong ratings caught (DEVIATES) | 0 of 14 (3 to a person) | 4 of 14 |

**Tuning set, our pipeline** ([docs/EVAL_TUNING.md](docs/EVAL_TUNING.md)): 0 wrong GOs of 267; clean GO pre-install 12 of 26, substitution 1 of 26; planted wrong ratings caught 4 of 25. The baseline on the tuning set is a partial run limited by the Groq free-tier daily quota ([docs/EVAL_TUNING_BASELINE.md](docs/EVAL_TUNING_BASELINE.md)): on clean photos it is correct 37 of 50 times against our 13, but it makes 5 wrong calls where we make 0.

The trade is stated plainly: we abstain far more often than the baseline, and we never said GO when we shouldn't have, while the baseline did. Counts, not rates.

Not scored by the harness: self-check withdrawals and verified write-backs are shown in the dashboard run (a duplicate ticket is withdrawn, an approved Site PR is written once and read back) and covered by unit tests. Time and cost per check are in `docs/perception_eval_tuning.md`.

## Timeline and status

| Phase | Dates | Ends with | Status (Dec 4) |
| --- | --- | --- | --- |
| 1. Foundations | Nov 21 - 23 | Verified photos + labels, records committed; schemas frozen | Done. `schemas-v1` tagged |
| 2. Core loop | Nov 24 - 27 | One photo -> verdict -> Site PR -> verified, end to end | Done |
| 3. Depth + integration | Nov 28 - Dec 1 | All three checks, MCP callable, tuning eval vs baseline | Done. The tuning baseline is a partial run (free-tier quota) |
| 4. Proof + ship | Dec 2 - 4 | Held-out run once, video, deck, **submit Dec 4** (Dec 5-6 buffer) | Held-out run and hosted demo done. Video and slides still to make, then submit: see [docs/SUBMISSION_CHECKLIST.md](docs/SUBMISSION_CHECKLIST.md) |

Full breakdown and cut order in [ROADMAP.md](ROADMAP.md). Work was tracked as GitHub issues under matching milestones.

**Cut, as planned:** signal tracker, site-walk voice, graph DB / embeddings, confidence calibration, team photos and datasheets (#5).

## Team

| Name | Role | Affiliation |
| --- | --- | --- |
| Shubhanshu Dubey | C. Verdict + Site PR spine · repo admin · eval harness and baseline · hosting | Newton School of Technology, ADYPU Pune |
| Vrushali Nanavati | A. Perception · review dashboard · demo | BS in Data Science and Applications, IIT Madras |
| Koushik Mishra | B. Records + MCP · review API · setup | BS in Data Science and Applications, IIT Madras |
| Vikas | D. Data: dataset, human-checked labels, held-out run | BS in Data Science and Applications, IIT Madras |

### Who built what

Every item is a merged PR or a closed issue; numbers are GitHub PR and issue numbers.

- **Shubhanshu Dubey:** repo setup, branch protection and CODEOWNERS (#9, #37); froze the shared schemas (#7, #38, #47). Built the Site PR spine: append-only ledger, state machine, write once with read-back verify (#17, #18, #39), self-check before a claim and reopen on recurrence (#24, #25, #49). Built the verdict engine: confidence from signals (#40) and the three checks, pre-install (#41), substitution (#44, #51, #59) and gate (#45). Wrote the tuning-set eval and failure review (#63), the baseline and planted record cases (#71), the Devpost draft (#64) and the hosted demo with gated live scanning (#75).
- **Vrushali Nanavati:** the whole perception module (#43): capture page, vision-model reader with the OCR-must-confirm rule, label-injection flag, delivery-ticket and crate-label reading, Groq provider. The review dashboard (#54, #56) and its wiring to the API (#77). Reader fixes found by the eval: reasons on every unread field and label handling (#68), cut-off identifiers and a Windows console crash (#69), phone-keyboard room tags (#73). Demo script and deck outline (#66), the partial tuning-set baseline results (#76), and the Kaya email (#1).
- **Koushik Mishra:** Project Alpha, the synthetic records (#50) with SQLite lookups and the sightings table (issues #6, #13, #14); the impact line from schedule float (#57); the review API (#52); the MCP server with six tools (#53); one-command setup and the README run section (#65); the write endpoint and mounting the dashboard in the API (#72).
- **Vikas:** pulled and filtered the public nameplate datasets (#3); transcribed the first 37 labels (#42) and checked all 45 labels against the photos, with the `human_checked` column (#67, #70). Drafted the first eval harness, baseline and planted-record work (#58, later rebuilt on the merged harness). Froze the rules (`rules-final`) and ran the single held-out run for both pipelines (#74, `docs/RESULTS.md`).

Most PRs were reviewed by Shubhanshu and Vrushali. The eval fixes in particular came from review: a miscounted headline caught on #63, and cut-off identifiers found while chasing #60.

## Contributing

Read [CONTRIBUTING.md](CONTRIBUTING.md) before your first PR. Short version: one issue per PR, branch from `main`, one teammate reviews, CI must be green, and `schemas.py` changes need two approvals.
