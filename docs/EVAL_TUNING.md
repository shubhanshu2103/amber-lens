# Tuning-set eval: our pipeline

Real reader, real Project Alpha records, real checks. Only the scenario mutations are synthetic (see
`eval/tuning.py`). Room scans are simulated. Labels are not yet human-checked (#4), so these numbers measure
agreement with the labels. Counts, not rates: the set is small.

- Run: 2026-11-30 17:33 IST, commit `07ad936`.
- Vision model: qwen/qwen3.8-27b. Vision cache at start: 11 entries. A cached read reports the cost of its original call, so the cost here is not what this run spent: $0.0245. Time: 33.2 s.
- Photos scored: **11** (8 labelled fully readable). Skipped: photo not on disk: 16.

| Scenario / check | Cases | Correct | Wrong GO | Abstained (miss) | Abstained, acceptable (unreadable) | Other wrong call |
|---|---|---|---|---|---|---|
| clean / pre_install | 11 | 6 | **0** | 2 | 3 | 0 |
| clean / substitution | 11 | 0 | **0** | 8 | 3 | 0 |
| wrong_room / pre_install | 11 | 6 | **0** | 2 | 3 | 0 |
| wrong_rating / substitution | 11 | 2 | **0** | 6 | 3 | 0 |
| unapproved / pre_install | 11 | 6 | **0** | 2 | 3 | 0 |
| unapproved / substitution | 11 | 11 | **0** | 0 | 0 | 0 |
| not_on_schedule / pre_install | 11 | 11 | **0** | 0 | 0 | 0 |
| **all** | 77 | 42 | **0** | 20 | 15 | 0 |

## Headline

- **Wrong GOs: 0** of 77 scored verdicts.
- GO on clean photos: pre-install **6 of 11**, substitution **0 of 11** (8 of the 11 are labelled fully readable).
- Planted wrong ratings caught (DEVIATES): **2 of 11**; 3 more went to a person on photos labelled hard to read.
- Model identifier read from the photo (model or catalog number): matches the label 6, read but no match 0, not read 5.

## Misses by cause (generated)

The first check that failed or lacked data, for every miss (acceptable abstentions left out).

| Cause | Misses |
|---|---|
| rating_voltage: no data | 8 |
| model_in_schedule: no data | 6 |
| model_matches_submittal: no data | 4 |
| rating_power: no data | 1 |
| rating_rated_current: no data | 1 |

## Notes from the failure review (hand-written, not regenerated: re-check after a rerun)

- **#60** readers agree but the field is marked DISPUTED (identical values, or only spacing or a unit apart).
  Behind the clean pre-install misses on Siemens and DP112, and the FM substitution miss.
- **#61** plates with two rating sets (50/60 Hz, delta/wye) don't read voltage. Behind most substitution misses.
- **#62** `ReadField.reason` is never set, so the output can't say why a field wasn't read.

## Every miss and acceptable abstention

| Photo | Scenario | Check | Expected | Got | Outcome | Why |
|---|---|---|---|---|---|---|
| baldor-m3538_01.jpg.jpg | clean | substitution | GO | CANT_MATCH | abstained | rating_voltage no data (expected 230/460 V, found not read) |
| baldor-m3538_01.jpg.jpg | wrong_rating | substitution | DEVIATES | CANT_MATCH | abstained | rating_voltage no data (expected 600 V, found not read) |
| baldor-m3538_blurred_01.jpg | clean | pre_install | GO | CANT_MATCH | abstained_ok | model_in_schedule no data (expected -, found not read) |
| baldor-m3538_blurred_01.jpg | clean | substitution | GO | CANT_MATCH | abstained_ok | model_matches_submittal no data (expected -, found not read) |
| baldor-m3538_blurred_01.jpg | wrong_room | pre_install | HOLD | CANT_MATCH | abstained_ok | model_in_schedule no data (expected -, found not read) |
| baldor-m3538_blurred_01.jpg | wrong_rating | substitution | DEVIATES | CANT_MATCH | abstained_ok | model_matches_submittal no data (expected -, found not read) |
| baldor-m3538_blurred_01.jpg | unapproved | pre_install | HOLD | CANT_MATCH | abstained_ok | model_in_schedule no data (expected -, found not read) |
| greeny-power-gs-632-2-b34_01.jpg.jpg | clean | substitution | GO | CANT_MATCH | abstained | rating_voltage no data (expected 400Δ/690Y V, found not read) |
| greeny-power-gs-632-2-b34_01.jpg.jpg | wrong_rating | substitution | DEVIATES | CANT_MATCH | abstained | rating_voltage no data (expected 600 V, found not read) |
| grower-select-t63kzdpa-1861_01.jpg.jpg | clean | substitution | GO | CANT_MATCH | abstained | rating_power no data (expected 1.5 HP, found not read) |
| hoyer-hmc2-160l-4_01.jpg.jpg | clean | substitution | GO | CANT_MATCH | abstained | rating_voltage no data (expected 400/690 V, found not read) |
| hoyer-hmc2-160l-4_01.jpg.jpg | wrong_rating | substitution | DEVIATES | CANT_MATCH | abstained | rating_voltage no data (expected 600 V, found not read) |
| hoyer-hmc2-160l-4_blurred_01.jpg | clean | pre_install | GO | CANT_MATCH | abstained_ok | model_in_schedule no data (expected -, found not read) |
| hoyer-hmc2-160l-4_blurred_01.jpg | clean | substitution | GO | CANT_MATCH | abstained_ok | model_matches_submittal no data (expected -, found not read) |
| hoyer-hmc2-160l-4_blurred_01.jpg | wrong_room | pre_install | HOLD | CANT_MATCH | abstained_ok | model_in_schedule no data (expected -, found not read) |
| hoyer-hmc2-160l-4_blurred_01.jpg | wrong_rating | substitution | DEVIATES | CANT_MATCH | abstained_ok | model_matches_submittal no data (expected -, found not read) |
| hoyer-hmc2-160l-4_blurred_01.jpg | unapproved | pre_install | HOLD | CANT_MATCH | abstained_ok | model_in_schedule no data (expected -, found not read) |
| mdi-ept0754_01.jpg.jpg | clean | substitution | GO | CANT_MATCH | abstained | rating_rated_current no data (expected 180/166/83 A, found not read) |
| mdi-ept0754_blurred_01.jpg | clean | pre_install | GO | CANT_MATCH | abstained_ok | model_in_schedule no data (expected -, found not read) |
| mdi-ept0754_blurred_01.jpg | clean | substitution | GO | CANT_MATCH | abstained_ok | model_matches_submittal no data (expected -, found not read) |
| mdi-ept0754_blurred_01.jpg | wrong_room | pre_install | HOLD | CANT_MATCH | abstained_ok | model_in_schedule no data (expected -, found not read) |
| mdi-ept0754_blurred_01.jpg | wrong_rating | substitution | DEVIATES | CANT_MATCH | abstained_ok | model_matches_submittal no data (expected -, found not read) |
| mdi-ept0754_blurred_01.jpg | unapproved | pre_install | HOLD | CANT_MATCH | abstained_ok | model_in_schedule no data (expected -, found not read) |
| motor-dp112b4-6_01.jpg.jpg | clean | pre_install | GO | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| motor-dp112b4-6_01.jpg.jpg | clean | substitution | GO | CANT_MATCH | abstained | model_matches_submittal no data (expected -, found not read) |
| motor-dp112b4-6_01.jpg.jpg | wrong_room | pre_install | HOLD | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| motor-dp112b4-6_01.jpg.jpg | wrong_rating | substitution | DEVIATES | CANT_MATCH | abstained | model_matches_submittal no data (expected -, found not read) |
| motor-dp112b4-6_01.jpg.jpg | unapproved | pre_install | HOLD | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| motor-fm-140156_01.jpg.jpg | clean | substitution | GO | CANT_MATCH | abstained | rating_voltage no data (expected 115/230 V, found not read) |
| motor-fm-140156_01.jpg.jpg | wrong_rating | substitution | DEVIATES | CANT_MATCH | abstained | rating_voltage no data (expected 600 V, found not read) |
| siemens-1le0001-1ab4-2-1fa4_01.jpg.jpg | clean | pre_install | GO | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| siemens-1le0001-1ab4-2-1fa4_01.jpg.jpg | clean | substitution | GO | CANT_MATCH | abstained | model_matches_submittal no data (expected -, found not read) |
| siemens-1le0001-1ab4-2-1fa4_01.jpg.jpg | wrong_room | pre_install | HOLD | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| siemens-1le0001-1ab4-2-1fa4_01.jpg.jpg | wrong_rating | substitution | DEVIATES | CANT_MATCH | abstained | model_matches_submittal no data (expected -, found not read) |
| siemens-1le0001-1ab4-2-1fa4_01.jpg.jpg | unapproved | pre_install | HOLD | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
