# Data

| Folder | What goes here | Owner |
| --- | --- | --- |
| `photos/tuning/` | 30 photos (3 of them blurred copies) we built and debugged on | D (Vikas) |
| `photos/heldout/` | 15 photos (2 of them blurred copies), a third of the models. **Nobody opens these while building.** Run once, after the rules froze (done: `docs/RESULTS.md`) | D (Vikas) |
| `datasheets/` | Empty on purpose: datasheets were planned and dropped (#5); the substitution check uses the approved submittal | D |
| `records/` | Project Alpha tables as CSV: `po_lines.csv`, `submittals.csv`, `schedule.csv`, `rooms.csv`, `deliveries.csv`, `sightings.csv` | B (Koushik) |
| `labels.csv` | Per-photo source, ratings, readability, split, and verdict metadata; see the CSV header and [`SOURCES.md`](SOURCES.md) | D |

All 45 labels were human-checked by Vikas against each photo on Nov 30 (`human_checked=yes`, #67, #70). Sources and licences are in [`SOURCES.md`](SOURCES.md).

## Photo rules
- Nameplates, crate labels, delivery tickets only. **No people in frame**; discard and retake if anyone appears.
- Name files `<model-slug>_<nn>_<condition>.jpg`, e.g. `daikin-ftkf50_03_glare.jpg`.
- Vary angle, distance, glare and wear on purpose.
- Split tuning / held-out **by model**, not by photo, so the held-out set has models the system never saw while tuning.
- Set `human_checked=yes` in `labels.csv` only after visually verifying the label values against the photo.

## Planted problems (record edits, not equipment edits)
Planted by `eval/tuning.py` on in-memory copies of the tables, never written to these CSVs. The scenarios the harness scores are wrong room, changed rating, approved suffix (must pass), unapproved submittal, not on the schedule, no PO line and model not in the records. The rest of the list below is covered by the dashboard run and the unit tests.

Wrong room · changed rating vs datasheet · approved equivalent suffix (must pass) · unapproved submittal · short / over delivery · "missing" item that has a sighting · unreadable plate · no PO line · label with an injection line.
