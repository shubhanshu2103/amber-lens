# Tuning-set eval: our pipeline

Real reader, real Project Alpha records, real checks. Only the scenario mutations are synthetic (see
`eval/tuning.py`). Room scans are simulated. Labels are not yet human-checked (#4), so these numbers measure
agreement with the labels. Counts, not rates: the set is small.

Photos scored: **11**. Labelled tuning photos skipped (not on disk, or model not in the records): 16.

| Scenario / check | Cases | Correct | Wrong GO | Abstained (CANT_MATCH) | Other wrong call |
|---|---|---|---|---|---|
| clean / pre_install | 11 | 9 | **0** | 2 | 0 |
| clean / substitution | 11 | 3 | **0** | 8 | 0 |
| wrong_room / pre_install | 11 | 9 | **0** | 2 | 0 |
| wrong_rating / substitution | 11 | 5 | **0** | 6 | 0 |
| unapproved / pre_install | 11 | 9 | **0** | 2 | 0 |
| unapproved / substitution | 11 | 11 | **0** | 0 | 0 |
| not_on_schedule / pre_install | 11 | 11 | **0** | 0 | 0 |
| **all** | 77 | 57 | **0** | 20 | 0 |

## Headline

- **Wrong GOs: 0** of 77 scored verdicts.
- GO coverage on clean photos: pre-install 9 of 11, substitution 3 of 11.
- Planted wrong ratings caught: 5 of 11 (the rest abstained: 6).
- Model identifier read from the photo (model or catalog number): matches the label 6, read but no match 0, not read 5.
- Time: 32.7 s for 11 photos (reads mostly from the vision cache). Cost recorded: $0.0245.

## Failure review

Every miss is a safe abstention (CANT_MATCH), never a wrong GO or a wrong HOLD. The patterns, each filed:

- **#60** readers agree but the field is marked DISPUTED (identical values, or only spacing or a unit apart).
  Causes both clean pre-install misses (Siemens, DP112) and the FM substitution miss.
- **#61** plates with two rating sets (50/60 Hz, delta/wye) don't read voltage. Causes most substitution misses.
- **#62** `ReadField.reason` is never set, so the output can't say why a field wasn't read.
- Blurred copies (3) come out CANT_MATCH, which is the right answer for them.

## Every miss

| Photo | Scenario | Check | Expected | Got | Why |
|---|---|---|---|---|---|
| baldor-m3538_01.jpg.jpg | clean | substitution | GO | CANT_MATCH | rating_voltage no data (expected 230/460 V, found not read) |
| baldor-m3538_01.jpg.jpg | wrong_rating | substitution | DEVIATES | CANT_MATCH | rating_voltage no data (expected 600 V, found not read) |
| greeny-power-gs-632-2-b34_01.jpg.jpg | clean | substitution | GO | CANT_MATCH | rating_voltage no data (expected 400Δ/690Y V, found not read) |
| greeny-power-gs-632-2-b34_01.jpg.jpg | wrong_rating | substitution | DEVIATES | CANT_MATCH | rating_voltage no data (expected 600 V, found not read) |
| grower-select-t63kzdpa-1861_01.jpg.jpg | clean | substitution | GO | CANT_MATCH | rating_power no data (expected 1.5 HP, found not read) |
| hoyer-hmc2-160l-4_01.jpg.jpg | clean | substitution | GO | CANT_MATCH | rating_voltage no data (expected 400/690 V, found not read) |
| hoyer-hmc2-160l-4_01.jpg.jpg | wrong_rating | substitution | DEVIATES | CANT_MATCH | rating_voltage no data (expected 600 V, found not read) |
| mdi-ept0754_01.jpg.jpg | clean | substitution | GO | CANT_MATCH | rating_rated_current no data (expected 180/166/83 A, found not read) |
| motor-dp112b4-6_01.jpg.jpg | clean | pre_install | GO | CANT_MATCH | model_in_schedule no data (expected -, found not read) |
| motor-dp112b4-6_01.jpg.jpg | clean | substitution | GO | CANT_MATCH | model_matches_submittal no data (expected -, found not read) |
| motor-dp112b4-6_01.jpg.jpg | wrong_room | pre_install | HOLD | CANT_MATCH | model_in_schedule no data (expected -, found not read) |
| motor-dp112b4-6_01.jpg.jpg | wrong_rating | substitution | DEVIATES | CANT_MATCH | model_matches_submittal no data (expected -, found not read) |
| motor-dp112b4-6_01.jpg.jpg | unapproved | pre_install | HOLD | CANT_MATCH | model_in_schedule no data (expected -, found not read) |
| motor-fm-140156_01.jpg.jpg | clean | substitution | GO | CANT_MATCH | rating_voltage no data (expected 115/230 V, found not read) |
| motor-fm-140156_01.jpg.jpg | wrong_rating | substitution | DEVIATES | CANT_MATCH | rating_voltage no data (expected 600 V, found not read) |
| siemens-1le0001-1ab4-2-1fa4_01.jpg.jpg | clean | pre_install | GO | CANT_MATCH | model_in_schedule no data (expected -, found not read) |
| siemens-1le0001-1ab4-2-1fa4_01.jpg.jpg | clean | substitution | GO | CANT_MATCH | model_matches_submittal no data (expected -, found not read) |
| siemens-1le0001-1ab4-2-1fa4_01.jpg.jpg | wrong_room | pre_install | HOLD | CANT_MATCH | model_in_schedule no data (expected -, found not read) |
| siemens-1le0001-1ab4-2-1fa4_01.jpg.jpg | wrong_rating | substitution | DEVIATES | CANT_MATCH | model_matches_submittal no data (expected -, found not read) |
| siemens-1le0001-1ab4-2-1fa4_01.jpg.jpg | unapproved | pre_install | HOLD | CANT_MATCH | model_in_schedule no data (expected -, found not read) |
