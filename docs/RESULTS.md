# Held-out results (#32)

The single, frozen-rules held-out run: ours and the baseline, each run once on the 15 held-out photos
never used while tuning, after the `rules-final` tag (commit `f35d483`). No re-runs after seeing
results, per the issue. Full per-pipeline detail (every miss, misses by cause) is in
[`EVAL_HELDOUT.md`](EVAL_HELDOUT.md) (ours) and [`EVAL_HELDOUT_BASELINE.md`](EVAL_HELDOUT_BASELINE.md)
(baseline).

- Run: 2026-12-03, commit `f35d483` (tag `rules-final`).
- Photos scored: **15** of 15 held-out photos (11 labelled fully readable).
- `rules-final` points at commit `f35d483`, which was made on the branch of #74 (it adds the `allow_heldout`
  switch the run needed) and is not an ancestor of `main`, because #74 was squash-merged. The verdict, records and
  reader logic on `main` are the same as at that tag: the only differences are the `allow_heldout` lines and #73's
  capture-page change (`git diff rules-final origin/main -- src/amber_lens/verdict src/amber_lens/records` is empty).
- To rerun, `eval/heldout.py` reads its Groq keys from a path on the machine that ran it (`ENV_PATH`). Set that to your
  own `.env` first. Do not rerun after seeing these results: they are the single frozen-rules run.

## Headline: ours vs. baseline

| Metric | Ours | Baseline |
|---|---|---|
| **Wrong GOs** | **0** of 142 | **18** of 142 |
| Clean GO, pre-install | 3 of 14 | 11 of 14 |
| Clean GO, substitution | 0 of 14 | 10 of 14 |
| Planted wrong ratings caught (DEVIATES) | 0 of 14 (3 to a person) | 4 of 14 (2 to a person) |
| Model identifier matched the label | 4 of 15 | not tracked (baseline reads no fields) |
| Time | 198.4 s | 355.6 s |
| Cost (list price; $0 on the free tier used) | $0.0392 | ~$0.005/call x ~99 calls |

## What this shows

Our rule-based pipeline abstains far more often (`CANT_MATCH` on most clean photos: only 3/14 and 0/14
clean GOs) but never once answers GO when it shouldn't, across all 142 scored verdicts. The baseline — one
multimodal model given the full project records and asked for a verdict, no deterministic checks, no
flag-not-guess — covers more ground (11/14 and 10/14 clean GOs) but gets **18 wrong GOs**, including:

- A wrong-room case answered GO (`weg-180m-02_01.jpg / wrong_room`) — the exact mistake that bolts
  equipment in the wrong place.
- 8 of 14 planted wrong-rating cases answered GO instead of DEVIATES.
- 7 of 14 pending-submittal (`unapproved`) cases answered GO instead of HOLD/not-GO.

**On that last 7:** our substitution check requires an approved submittal; the baseline's prompt says
"approved submittal" but never spells out that a pending one means CANT_MATCH, so those 7 may be partly a
prompt-wording gap rather than a pure reasoning failure. Without them, the baseline is still **11 wrong
GOs vs. 0** (8 wrong ratings, plus 3 pre-install: wrong room, unapproved, no PO line) — quoting 18 here
with this note, rather than silently dropping the 7, so the comparison can't be read as a stacked prompt.

This is the trust-rule bet the project is built on (`GO needs every check sourced`, `flag, never guess`)
paying off on data neither pipeline tuned against.

## Known caveats on this run

- Four of the five Groq keys used (`rk`, `vk`, `mota`, `mota2`) hit their 200K-token daily cap partway
  through and were dropped from rotation; a fifth key (`dish`) carried the run to completion. This
  doesn't affect the results above (same frozen code, same model, same prompts — just a different
  account paying for the last several calls), but it means a same-day re-run would need fresh keys.
- One case (`daikin-uaty09jy1_01.jpg / not_on_schedule`, baseline) consistently hit Groq's
  `max_completion_tokens` limit before finishing valid JSON. It is scored `CANT_MATCH`, the correct
  "flag, never guess" outcome for an unparseable answer — not a crash, not a GO.
