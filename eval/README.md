# Evaluation

`eval/` scores our system and a plain baseline on the same photos, as counts.

| File | What it does |
| --- | --- |
| `tuning.py` | The harness. Reads each photo with the real reader and runs the real checks against the real Project Alpha records, once clean and once per planted scenario. Writes `docs/EVAL_TUNING.md` |
| `baseline.py` | The baseline: one multimodal model gets the photo, the scanned room and the full record tables in one prompt and answers both verdicts. No format rules, no OCR cross-check, no flag-not-guess. It never sees the label |
| `heldout.py` | The single held-out run on the frozen rules, for both pipelines (#32). Writes `docs/EVAL_HELDOUT.md` and `docs/EVAL_HELDOUT_BASELINE.md`. Do not rerun it |

## Run (tuning set)

```bash
python -m eval.tuning                       # ours, writes docs/EVAL_TUNING.md (about 2 minutes with cached reads)
python -m eval.tuning --pipeline baseline   # the baseline, writes docs/EVAL_TUNING_BASELINE.md
```

Both need `GROQ_API_KEY` for any photo whose answer is not already in the on-disk cache. The baseline is slow on the
Groq free tier: each call sends the photo plus all the records, about one call a minute, so a full pass is about 185
calls. Answers are cached per photo and prompt, so an interrupted run resumes.

## What is scored

Each photo is checked **clean** and with a record change planted on an in-memory copy of the tables (never written to
`data/records/`):

| Scenario | What changes | The right answer |
| --- | --- | --- |
| clean | nothing | GO (pre-install and substitution) |
| wrong_room | the scan is in another room | HOLD |
| wrong_rating | the approved voltage is changed | DEVIATES |
| unapproved | the submittal is pending | pre-install HOLD, substitution not GO |
| not_on_schedule | the model is removed from the schedule | not GO |
| no_po_line | the PO line is removed | HOLD |
| approved_suffix | the record has the model minus its last two characters, with the suffix allowed | GO |
| not_in_records | the photo's model is not in the records | neither check may GO |

Outcomes: `correct`, `wrong_go` (the mistake that matters, target 0), `abstained` (a miss), `abstained_ok` (CANT_MATCH on
a photo labelled hard to read, never counted as correct), `wrong_call`. The headline counts GO by verdict code, so
abstaining cannot pass for accuracy. The harness refuses a label row with `true_verdict` filled in and raises on any
held-out path.

## Results

- Tuning set, ours: `docs/EVAL_TUNING.md` (0 wrong GOs of 267).
- Tuning set, baseline: `docs/EVAL_TUNING_BASELINE.md` (a partial run, free-tier quota).
- Held-out, ours and baseline, once: `docs/RESULTS.md` (0 vs 18 wrong GOs of 142).

The held-out split was run **once**, after the rules were frozen (tag `rules-final`). It is not rerun to improve a number.
`heldout.py` reads its Groq keys from `ENV_PATH` on the machine that ran it; point that at your own `.env` if you ever
need to reproduce the run.
