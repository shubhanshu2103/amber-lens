# Tuning-set eval: baseline (one multimodal model, no rules)

**Partial run, limited by the Groq free tier.** The free tier allows 200K tokens a day for this model, and the full
7-scenario run needs about 185 calls (about 760K tokens). This run used half of one day's quota, so it covers:

- **Scenario:** `clean` only (no planted problem), plus the 4 tuning photos whose model is not in the records
  (must not GO). `wrong_rating` and the other planted scenarios were **not** run.
- **Photos:** 29 of the 30 tuning photos (25 clean, 4 not in the records). `trane-rtac-3504_01` was not reached.
- **No held-out photos.**

Because `clean` has no planted problem, GO is the right answer on every clean case, so **this run cannot show wrong
GOs**. The wrong-GO comparison needs the planted scenarios, which are the next run.

- Run: 2026-12-04, `python -m eval.tuning --pipeline baseline` (scenarios limited to clean, within a 100K-token budget).
- Model: `qwen/qwen3.8-27b` on Groq, the same model our reader uses. 28 answers: 17 new calls (96,299 tokens) and 11 from
  the cache. Every answer is cached, so the next run resumes for free.
- The baseline gets the photo, the scanned room and the full record tables, never the label (see `eval/baseline.py`).
- Counts, not rates. "Correct" is agreement with the human-checked labels (#67).

## Side by side, same photos and cases

| Case | Cases | Ours: correct | Ours: other wrong call | Ours: to a person | Baseline: correct | Baseline: other wrong call | Baseline: to a person |
| --- | --- | --- | --- | --- | --- | --- | --- |
| clean / pre_install | 25 | 12 | **0** | 13 (3 acceptable) | 19 | **2** | 4 (3 acceptable) |
| clean / substitution | 25 | 1 | **0** | 24 (3 acceptable) | 18 | **3** | 4 (3 acceptable) |
| not in records / both | 8 | 8 | 0 | 0 | 8 | 0 | 0 |

"Other wrong call" is a HOLD or DEVIATES on an item that matches its records. "Acceptable" means CANT_MATCH on a photo
labelled hard to read.

## What it shows so far

- On clean photos the baseline decides far more often (37 of 50 correct vs our 13 of 50), but it also makes **5 wrong
  calls** (a HOLD or DEVIATES on a correct item), where ours makes **0**: ours sends what it can't confirm to a person.
- Neither system says GO for a model that isn't in the records.
- Whether the baseline says GO on planted problems (wrong room, wrong rating, unapproved, off the schedule) is not
  answered by this partial run. The held-out run answers it: the baseline gave 18 wrong GOs of 142 against our 0
  (`docs/RESULTS.md`).
