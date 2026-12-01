# Amber Lens

**Kaya AI Grand Challenge (Edition 2) · Track 02: Contextual Intelligence · Students division**

Amber Lens is a phone-camera agent that checks equipment and deliveries on a construction site against the project's procurement records, and turns every mismatch into a **Site PR**: a reviewable, evidence-backed change to the order that a person approves and the system then verifies.

> Other teams give Amber eyes. We give Amber eyes that file paperwork.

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
| D. Data, eval + demo | `data/`, `eval/`, `src/amber_lens/ui/` | Vikas (data) · Vrushali (demo) · Shubhanshu (eval support) | Nameplate datasets, hand-verified labels, team photos, planted problems, held-out set, baseline, metrics, review UI, video, deck |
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

The runner checks the tuning photos against `data/records/`, never touches the held-out photos, and plants a few
labelled problems (one wrong room, two over-delivered tickets). Rerun it to reset the queue.
The dashboard approves and rejects Site PRs through the API's endpoints.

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

## Models, cost and speed

A vision model on Groq (`qwen/qwen3.8-27b`) reads each field, and a field only counts as read when RapidOCR and Tesseract
find the same characters on the photo. The YuNet face detector (best-effort) runs on the laptop serving the capture page, before any photo is saved or
sent to the vision model.
A check takes about 5.3 s and costs about $0.0025 at Groq's list price (the free tier charges nothing), from the
perception tuning eval. Details in `src/amber_lens/perception/README.md` and `docs/EVAL_TUNING.md` once #63 is merged.


## Data and honesty

- **Nameplate photos are real.** Most come from public, openly licensed datasets (see `data/SOURCES.md`), plus a few photos we took ourselves. No people in any frame.
- **Labels are being hand-checked.** The public datasets ship auto-generated labels with errors, and our first labels were read off the photos by a model. A photo counts as verified only once `human_checked` is filled in `data/labels.csv`. Until then, results on it measure agreement with that label, not accuracy.
- **Records are synthetic.** Project Alpha (POs, approved submittals, schedule, rooms, deliveries) is written by us around the verified equipment. Approved values come from the verified nameplate, and planted problems are made by editing the records.
- **Datasheets where we have them.** For a handful of products we also attach the official datasheet PDF; the substitution check does not depend on it.
- **No model training.** We read nameplates with a pretrained vision model plus OCR and format rules. Photos are used for **evaluation**, not training.
- **Held-out set.** About a third of the models live in `data/photos/heldout/` and nobody tunes on them. Rules and thresholds are frozen before the single held-out run.

## Known limits

Things a reader should know before trusting a number or a verdict:

- **Agreement, not accuracy, until labels are human-checked.** Both the labels and the reader are model-based, so their mistakes can line up. We report counts, not rates: the tuning set is 35 photos and the held-out set is smaller, so "0 wrong GOs" on about 15 photos only says the true error rate is probably under about 20%.
- **Coverage is low by design.** The reader marks a field READ only when OCR finds the same characters on the photo. On the tuning set that is 39-41 of 94 key values, so many photos end in `CANT_MATCH`. We report GO coverage next to wrong GOs so abstaining can't pass for accuracy.
- **A GO means "this model belongs in this room", not "this exact unit".** Nameplates carry no equipment tag, and several units of one model look the same to us. The schedule match is by model and room.
- **Equivalence means an allowed suffix only.** The substitution check does not know that a different brand or model is electrically equivalent. Anything not on the allowed list is `CANT_MATCH`.
- **Partial deliveries** are compared with the outstanding quantity (PO quantity minus what was already received), so the gate check needs the receipts recorded.
- **Project Alpha is synthetic and built around the same labels**, so the evaluation tests our rules against planted problems, not real-world record mess.
- **Privacy:** photos are sent to a hosted vision API after an on-device face check. The face check only catches visible faces, and capture also asks the user to confirm no people are in the frame.
- **The hosted vision model is a preview model** that can be withdrawn at short notice, and the free tier allows only a few checks a minute. The model is one setting, and a local model is the offline fallback.

## Evaluation

Reported for our system **and** a plain baseline (one multimodal model, photo + records in a prompt, no rules, no flag-not-guess), on the same held-out set, as counts:

| Metric | Why |
| --- | --- |
| Wrong GOs | The mistake that bolts equipment in the wrong place. Target 0 |
| GO coverage | True GOs we actually said GO to, so "0 wrong GOs" can't be won by abstaining |
| Abstention rate | How often we said `CANT_MATCH` |
| Substitutions caught | Planted rating changes flagged as `DEVIATES` |
| Equivalent-suffix false alarms | Approved equivalents wrongly flagged |
| Delivery discrepancies caught | Planted short / over lines |
| Self-check withdrawals | Wrong fixes the agent dropped itself |
| Verified write-backs | Approved changes confirmed by read-back |
| Time and cost per check | Seconds and $ / ₹ per photo |

## Timeline

| Phase | Dates | Ends with |
| --- | --- | --- |
| 1. Foundations | Nov 21 - 23 | Verified photos + labels, records committed; schemas frozen |
| 2. Core loop | Nov 24 - 27 | One photo -> verdict -> Site PR -> verified, end to end |
| 3. Depth + integration | Nov 28 - Dec 1 | All three checks, MCP callable, tuning eval vs baseline |
| 4. Proof + ship | Dec 2 - 4 | Held-out run once, video, deck, **submit Dec 4** (Dec 5-6 buffer) |

Full breakdown and cut order in [ROADMAP.md](ROADMAP.md). Work is tracked as GitHub issues under matching milestones.

**Cut unless ahead:** signal tracker, site-walk voice, graph DB / embeddings, confidence calibration.

## Team

| Name | Role | Affiliation |
| --- | --- | --- |
| Shubhanshu Dubey | C. Verdict + Site PR spine · repo admin · eval support | Newton School of Technology, ADYPU Pune |
| Vrushali Nanavati | A. Perception · demo · mentor hours + Kaya email | _TBD_ |
| Koushik Mishra | B. Records + MCP | _TBD_ |
| Vikas | D. Data collection | _TBD_ |

## Contributing

Read [CONTRIBUTING.md](CONTRIBUTING.md) before your first PR. Short version: one issue per PR, branch from `main`, one teammate reviews, CI must be green, and `schemas.py` changes need two approvals.
