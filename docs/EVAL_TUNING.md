# Tuning-set eval: our pipeline

Real reader, real Project Alpha records, real checks. Only the scenario mutations are synthetic (see
`eval/tuning.py`). Room scans are simulated. Labels are marked `human_checked` (#67). Counts, not rates:
the set is small.

- Run: 2026-12-01 02:00 IST, commit `8e1f1e4`.
- Vision model: qwen/qwen3.8-27b. Vision cache at start: 36 entries. A cached read reports the cost of its original call, so the cost here is not what this run spent: $0.0705. Time: 122.8 s.
- Photos scored: **30** (22 labelled fully readable). Skipped: none.

| Scenario / check | Cases | Correct | Wrong GO | Abstained (miss) | Abstained, acceptable (unreadable) | Other wrong call |
|---|---|---|---|---|---|---|
| clean / pre_install | 26 | 10 | **0** | 12 | 4 | 0 |
| clean / substitution | 26 | 1 | **0** | 21 | 4 | 0 |
| wrong_room / pre_install | 26 | 10 | **0** | 12 | 4 | 0 |
| wrong_rating / substitution | 25 | 4 | **0** | 17 | 4 | 0 |
| unapproved / pre_install | 26 | 10 | **0** | 12 | 4 | 0 |
| unapproved / substitution | 26 | 26 | **0** | 0 | 0 | 0 |
| not_on_schedule / pre_install | 26 | 26 | **0** | 0 | 0 | 0 |
| no_po_line / pre_install | 26 | 10 | **0** | 12 | 4 | 0 |
| approved_suffix / pre_install | 26 | 10 | **0** | 12 | 4 | 0 |
| approved_suffix / substitution | 26 | 1 | **0** | 21 | 4 | 0 |
| not_in_records / pre_install | 4 | 4 | **0** | 0 | 0 | 0 |
| not_in_records / substitution | 4 | 4 | **0** | 0 | 0 | 0 |
| **all** | 267 | 116 | **0** | 119 | 32 | 0 |

## Headline

- **Wrong GOs: 0** of 267 scored verdicts.
- GO on clean photos: pre-install **10 of 26**, substitution **1 of 26** (22 of the 26 are labelled fully readable).
- Planted wrong ratings caught (DEVIATES): **4 of 25**; 4 more went to a person on photos labelled hard to read.
- Model identifier read from the photo (model or catalog number): matches the label 10, read but no match 3, not read 17.

## Misses by cause (generated)

The first check that failed or lacked data, for every miss (acceptable abstentions left out).

| Cause | Misses |
|---|---|
| model_in_schedule: no data | 60 |
| model_matches_submittal: no data | 36 |
| rating_voltage: no data | 15 |
| rating_power: no data | 4 |
| ratings_present: no data | 2 |
| rating_rated_current: no data | 2 |

## Notes from the failure review (hand-written, not regenerated: re-check after a rerun)

- **#60** readers agree but the field is marked DISPUTED. On the 30-photo run this is the largest cause: the model
  number is DISPUTED with vision and OCR reading exactly the same text on Linde, Lowara, Nord, Pedrollo, both
  Siemens and Toshiba, and only spacing apart on DP112 and Saro.
- **#61** plates with two rating sets (50/60 Hz, delta/wye) don't read voltage. Behind most substitution misses.
- **#62** `ReadField.reason` is never set, so the output can't say why a field wasn't read.
- Three plates (Bosch, Carrier, Nissha) read another number off the plate as the identifier. None is in the records,
  so each came out CANT_MATCH, not GO. The four models not in the records are scored as must-not-GO, and none went.

## Every miss and acceptable abstention

| Photo | Scenario | Check | Expected | Got | Outcome | Why |
|---|---|---|---|---|---|---|
| MTU-DS00600-CSDG-4509-10.jpg | clean | substitution | GO | CANT_MATCH | abstained | rating_power no data (expected 600 kW, found not read) |
| MTU-DS00600-CSDG-4509-10.jpg | approved_suffix | substitution | GO | CANT_MATCH | abstained | rating_power no data (expected 600 kW, found not read) |
| NEW-BRINKMANN-PUMPS-SAL602220001-PUMP-22KW-220-240V-380-420V-SAL602220001-175494050603-4.png | clean | pre_install | GO | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| NEW-BRINKMANN-PUMPS-SAL602220001-PUMP-22KW-220-240V-380-420V-SAL602220001-175494050603-4.png | clean | substitution | GO | CANT_MATCH | abstained | model_matches_submittal no data (expected -, found not read) |
| NEW-BRINKMANN-PUMPS-SAL602220001-PUMP-22KW-220-240V-380-420V-SAL602220001-175494050603-4.png | wrong_room | pre_install | HOLD | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| NEW-BRINKMANN-PUMPS-SAL602220001-PUMP-22KW-220-240V-380-420V-SAL602220001-175494050603-4.png | wrong_rating | substitution | DEVIATES | CANT_MATCH | abstained | model_matches_submittal no data (expected -, found not read) |
| NEW-BRINKMANN-PUMPS-SAL602220001-PUMP-22KW-220-240V-380-420V-SAL602220001-175494050603-4.png | unapproved | pre_install | HOLD | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| NEW-BRINKMANN-PUMPS-SAL602220001-PUMP-22KW-220-240V-380-420V-SAL602220001-175494050603-4.png | no_po_line | pre_install | HOLD | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| NEW-BRINKMANN-PUMPS-SAL602220001-PUMP-22KW-220-240V-380-420V-SAL602220001-175494050603-4.png | approved_suffix | pre_install | GO | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| NEW-BRINKMANN-PUMPS-SAL602220001-PUMP-22KW-220-240V-380-420V-SAL602220001-175494050603-4.png | approved_suffix | substitution | GO | CANT_MATCH | abstained | model_matches_submittal no data (expected -, found not read) |
| abb-m2qa132s4a_01.jpg | clean | pre_install | GO | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| abb-m2qa132s4a_01.jpg | clean | substitution | GO | CANT_MATCH | abstained | model_matches_submittal no data (expected -, found not read) |
| abb-m2qa132s4a_01.jpg | wrong_room | pre_install | HOLD | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| abb-m2qa132s4a_01.jpg | wrong_rating | substitution | DEVIATES | CANT_MATCH | abstained | model_matches_submittal no data (expected -, found not read) |
| abb-m2qa132s4a_01.jpg | unapproved | pre_install | HOLD | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| abb-m2qa132s4a_01.jpg | no_po_line | pre_install | HOLD | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| abb-m2qa132s4a_01.jpg | approved_suffix | pre_install | GO | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| abb-m2qa132s4a_01.jpg | approved_suffix | substitution | GO | CANT_MATCH | abstained | model_matches_submittal no data (expected -, found not read) |
| baldor-m3538_01.jpg.jpg | clean | substitution | GO | CANT_MATCH | abstained | rating_voltage no data (expected 230/460 V, found not read) |
| baldor-m3538_01.jpg.jpg | wrong_rating | substitution | DEVIATES | CANT_MATCH | abstained | rating_voltage no data (expected 600 V, found not read) |
| baldor-m3538_01.jpg.jpg | approved_suffix | substitution | GO | CANT_MATCH | abstained | rating_voltage no data (expected 230/460 V, found not read) |
| baldor-m3538_blurred_01.jpg | clean | pre_install | GO | CANT_MATCH | abstained_ok | model_in_schedule no data (expected -, found not read) |
| baldor-m3538_blurred_01.jpg | clean | substitution | GO | CANT_MATCH | abstained_ok | model_matches_submittal no data (expected -, found not read) |
| baldor-m3538_blurred_01.jpg | wrong_room | pre_install | HOLD | CANT_MATCH | abstained_ok | model_in_schedule no data (expected -, found not read) |
| baldor-m3538_blurred_01.jpg | wrong_rating | substitution | DEVIATES | CANT_MATCH | abstained_ok | model_matches_submittal no data (expected -, found not read) |
| baldor-m3538_blurred_01.jpg | unapproved | pre_install | HOLD | CANT_MATCH | abstained_ok | model_in_schedule no data (expected -, found not read) |
| baldor-m3538_blurred_01.jpg | no_po_line | pre_install | HOLD | CANT_MATCH | abstained_ok | model_in_schedule no data (expected -, found not read) |
| baldor-m3538_blurred_01.jpg | approved_suffix | pre_install | GO | CANT_MATCH | abstained_ok | model_in_schedule no data (expected -, found not read) |
| baldor-m3538_blurred_01.jpg | approved_suffix | substitution | GO | CANT_MATCH | abstained_ok | model_matches_submittal no data (expected -, found not read) |
| cat-3508_01.jpg | clean | substitution | GO | CANT_MATCH | abstained | ratings_present no data (expected -, found not read) |
| cat-3508_01.jpg | approved_suffix | substitution | GO | CANT_MATCH | abstained | ratings_present no data (expected -, found not read) |
| greeny-power-gs-632-2-b34_01.jpg.jpg | clean | substitution | GO | CANT_MATCH | abstained | rating_voltage no data (expected 400Δ/690Y V, found not read) |
| greeny-power-gs-632-2-b34_01.jpg.jpg | wrong_rating | substitution | DEVIATES | CANT_MATCH | abstained | rating_voltage no data (expected 600 V, found not read) |
| greeny-power-gs-632-2-b34_01.jpg.jpg | approved_suffix | substitution | GO | CANT_MATCH | abstained | rating_voltage no data (expected 400Δ/690Y V, found not read) |
| grower-select-t63kzdpa-1861_01.jpg.jpg | clean | substitution | GO | CANT_MATCH | abstained | rating_power no data (expected 1.5 HP, found not read) |
| grower-select-t63kzdpa-1861_01.jpg.jpg | approved_suffix | substitution | GO | CANT_MATCH | abstained | rating_power no data (expected 1.5 HP, found not read) |
| hitachi-075le-8sb_01.jpg | clean | pre_install | GO | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| hitachi-075le-8sb_01.jpg | clean | substitution | GO | CANT_MATCH | abstained | model_matches_submittal no data (expected -, found not read) |
| hitachi-075le-8sb_01.jpg | wrong_room | pre_install | HOLD | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| hitachi-075le-8sb_01.jpg | wrong_rating | substitution | DEVIATES | CANT_MATCH | abstained | model_matches_submittal no data (expected -, found not read) |
| hitachi-075le-8sb_01.jpg | unapproved | pre_install | HOLD | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| hitachi-075le-8sb_01.jpg | no_po_line | pre_install | HOLD | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| hitachi-075le-8sb_01.jpg | approved_suffix | pre_install | GO | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| hitachi-075le-8sb_01.jpg | approved_suffix | substitution | GO | CANT_MATCH | abstained | model_matches_submittal no data (expected -, found not read) |
| hoyer-hmc2-160l-4_01.jpg.jpg | clean | substitution | GO | CANT_MATCH | abstained | rating_voltage no data (expected 400/690 V, found not read) |
| hoyer-hmc2-160l-4_01.jpg.jpg | wrong_rating | substitution | DEVIATES | CANT_MATCH | abstained | rating_voltage no data (expected 600 V, found not read) |
| hoyer-hmc2-160l-4_01.jpg.jpg | approved_suffix | substitution | GO | CANT_MATCH | abstained | rating_voltage no data (expected 400/690 V, found not read) |
| hoyer-hmc2-160l-4_blurred_01.jpg | clean | pre_install | GO | CANT_MATCH | abstained_ok | model_in_schedule no data (expected -, found not read) |
| hoyer-hmc2-160l-4_blurred_01.jpg | clean | substitution | GO | CANT_MATCH | abstained_ok | model_matches_submittal no data (expected -, found not read) |
| hoyer-hmc2-160l-4_blurred_01.jpg | wrong_room | pre_install | HOLD | CANT_MATCH | abstained_ok | model_in_schedule no data (expected -, found not read) |
| hoyer-hmc2-160l-4_blurred_01.jpg | wrong_rating | substitution | DEVIATES | CANT_MATCH | abstained_ok | model_matches_submittal no data (expected -, found not read) |
| hoyer-hmc2-160l-4_blurred_01.jpg | unapproved | pre_install | HOLD | CANT_MATCH | abstained_ok | model_in_schedule no data (expected -, found not read) |
| hoyer-hmc2-160l-4_blurred_01.jpg | no_po_line | pre_install | HOLD | CANT_MATCH | abstained_ok | model_in_schedule no data (expected -, found not read) |
| hoyer-hmc2-160l-4_blurred_01.jpg | approved_suffix | pre_install | GO | CANT_MATCH | abstained_ok | model_in_schedule no data (expected -, found not read) |
| hoyer-hmc2-160l-4_blurred_01.jpg | approved_suffix | substitution | GO | CANT_MATCH | abstained_ok | model_matches_submittal no data (expected -, found not read) |
| lafert-3842518058-870_01.jpg | clean | substitution | GO | CANT_MATCH | abstained | rating_voltage no data (expected 230/400 V, found not read) |
| lafert-3842518058-870_01.jpg | wrong_rating | substitution | DEVIATES | CANT_MATCH | abstained | rating_voltage no data (expected 600 V, found not read) |
| lafert-3842518058-870_01.jpg | approved_suffix | substitution | GO | CANT_MATCH | abstained | rating_voltage no data (expected 230/400 V, found not read) |
| lowara-plm112rb14s6-340_01.jpg | clean | pre_install | GO | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| lowara-plm112rb14s6-340_01.jpg | clean | substitution | GO | CANT_MATCH | abstained | model_matches_submittal no data (expected -, found not read) |
| lowara-plm112rb14s6-340_01.jpg | wrong_room | pre_install | HOLD | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| lowara-plm112rb14s6-340_01.jpg | wrong_rating | substitution | DEVIATES | CANT_MATCH | abstained | model_matches_submittal no data (expected -, found not read) |
| lowara-plm112rb14s6-340_01.jpg | unapproved | pre_install | HOLD | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| lowara-plm112rb14s6-340_01.jpg | no_po_line | pre_install | HOLD | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| lowara-plm112rb14s6-340_01.jpg | approved_suffix | pre_install | GO | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| lowara-plm112rb14s6-340_01.jpg | approved_suffix | substitution | GO | CANT_MATCH | abstained | model_matches_submittal no data (expected -, found not read) |
| mdi-ept0754_01.jpg.jpg | clean | substitution | GO | CANT_MATCH | abstained | rating_rated_current no data (expected 180/166/83 A, found not read) |
| mdi-ept0754_01.jpg.jpg | approved_suffix | substitution | GO | CANT_MATCH | abstained | rating_rated_current no data (expected 180/166/83 A, found not read) |
| mdi-ept0754_blurred_01.jpg | clean | pre_install | GO | CANT_MATCH | abstained_ok | model_in_schedule no data (expected -, found not read) |
| mdi-ept0754_blurred_01.jpg | clean | substitution | GO | CANT_MATCH | abstained_ok | model_matches_submittal no data (expected -, found not read) |
| mdi-ept0754_blurred_01.jpg | wrong_room | pre_install | HOLD | CANT_MATCH | abstained_ok | model_in_schedule no data (expected -, found not read) |
| mdi-ept0754_blurred_01.jpg | wrong_rating | substitution | DEVIATES | CANT_MATCH | abstained_ok | model_matches_submittal no data (expected -, found not read) |
| mdi-ept0754_blurred_01.jpg | unapproved | pre_install | HOLD | CANT_MATCH | abstained_ok | model_in_schedule no data (expected -, found not read) |
| mdi-ept0754_blurred_01.jpg | no_po_line | pre_install | HOLD | CANT_MATCH | abstained_ok | model_in_schedule no data (expected -, found not read) |
| mdi-ept0754_blurred_01.jpg | approved_suffix | pre_install | GO | CANT_MATCH | abstained_ok | model_in_schedule no data (expected -, found not read) |
| mdi-ept0754_blurred_01.jpg | approved_suffix | substitution | GO | CANT_MATCH | abstained_ok | model_matches_submittal no data (expected -, found not read) |
| motor-dp112b4-6_01.jpg.jpg | clean | pre_install | GO | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| motor-dp112b4-6_01.jpg.jpg | clean | substitution | GO | CANT_MATCH | abstained | model_matches_submittal no data (expected -, found not read) |
| motor-dp112b4-6_01.jpg.jpg | wrong_room | pre_install | HOLD | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| motor-dp112b4-6_01.jpg.jpg | wrong_rating | substitution | DEVIATES | CANT_MATCH | abstained | model_matches_submittal no data (expected -, found not read) |
| motor-dp112b4-6_01.jpg.jpg | unapproved | pre_install | HOLD | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| motor-dp112b4-6_01.jpg.jpg | no_po_line | pre_install | HOLD | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| motor-dp112b4-6_01.jpg.jpg | approved_suffix | pre_install | GO | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| motor-dp112b4-6_01.jpg.jpg | approved_suffix | substitution | GO | CANT_MATCH | abstained | model_matches_submittal no data (expected -, found not read) |
| motor-fm-140156_01.jpg.jpg | clean | substitution | GO | CANT_MATCH | abstained | rating_voltage no data (expected 115/230 V, found not read) |
| motor-fm-140156_01.jpg.jpg | wrong_rating | substitution | DEVIATES | CANT_MATCH | abstained | rating_voltage no data (expected 600 V, found not read) |
| motor-fm-140156_01.jpg.jpg | approved_suffix | substitution | GO | CANT_MATCH | abstained | rating_voltage no data (expected 115/230 V, found not read) |
| nissha-nes400em_01.jpg | clean | pre_install | GO | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| nissha-nes400em_01.jpg | clean | substitution | GO | CANT_MATCH | abstained | model_matches_submittal no data (expected -, found not read) |
| nissha-nes400em_01.jpg | wrong_room | pre_install | HOLD | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| nissha-nes400em_01.jpg | wrong_rating | substitution | DEVIATES | CANT_MATCH | abstained | model_matches_submittal no data (expected -, found not read) |
| nissha-nes400em_01.jpg | unapproved | pre_install | HOLD | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| nissha-nes400em_01.jpg | no_po_line | pre_install | HOLD | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| nissha-nes400em_01.jpg | approved_suffix | pre_install | GO | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| nissha-nes400em_01.jpg | approved_suffix | substitution | GO | CANT_MATCH | abstained | model_matches_submittal no data (expected -, found not read) |
| nord-sk71la-4-bre5_01.jpg | clean | pre_install | GO | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| nord-sk71la-4-bre5_01.jpg | clean | substitution | GO | CANT_MATCH | abstained | model_matches_submittal no data (expected -, found not read) |
| nord-sk71la-4-bre5_01.jpg | wrong_room | pre_install | HOLD | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| nord-sk71la-4-bre5_01.jpg | wrong_rating | substitution | DEVIATES | CANT_MATCH | abstained | model_matches_submittal no data (expected -, found not read) |
| nord-sk71la-4-bre5_01.jpg | unapproved | pre_install | HOLD | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| nord-sk71la-4-bre5_01.jpg | no_po_line | pre_install | HOLD | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| nord-sk71la-4-bre5_01.jpg | approved_suffix | pre_install | GO | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| nord-sk71la-4-bre5_01.jpg | approved_suffix | substitution | GO | CANT_MATCH | abstained | model_matches_submittal no data (expected -, found not read) |
| pedrollo-jswm-2ax_01.webp | clean | pre_install | GO | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| pedrollo-jswm-2ax_01.webp | clean | substitution | GO | CANT_MATCH | abstained | model_matches_submittal no data (expected -, found not read) |
| pedrollo-jswm-2ax_01.webp | wrong_room | pre_install | HOLD | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| pedrollo-jswm-2ax_01.webp | wrong_rating | substitution | DEVIATES | CANT_MATCH | abstained | model_matches_submittal no data (expected -, found not read) |
| pedrollo-jswm-2ax_01.webp | unapproved | pre_install | HOLD | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| pedrollo-jswm-2ax_01.webp | no_po_line | pre_install | HOLD | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| pedrollo-jswm-2ax_01.webp | approved_suffix | pre_install | GO | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| pedrollo-jswm-2ax_01.webp | approved_suffix | substitution | GO | CANT_MATCH | abstained | model_matches_submittal no data (expected -, found not read) |
| saro-sr25-generator_01.jpg | clean | pre_install | GO | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| saro-sr25-generator_01.jpg | clean | substitution | GO | CANT_MATCH | abstained | model_matches_submittal no data (expected -, found not read) |
| saro-sr25-generator_01.jpg | wrong_room | pre_install | HOLD | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| saro-sr25-generator_01.jpg | wrong_rating | substitution | DEVIATES | CANT_MATCH | abstained | model_matches_submittal no data (expected -, found not read) |
| saro-sr25-generator_01.jpg | unapproved | pre_install | HOLD | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| saro-sr25-generator_01.jpg | no_po_line | pre_install | HOLD | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| saro-sr25-generator_01.jpg | approved_suffix | pre_install | GO | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| saro-sr25-generator_01.jpg | approved_suffix | substitution | GO | CANT_MATCH | abstained | model_matches_submittal no data (expected -, found not read) |
| siemens-1le0001-1ab4-2-1fa4_01.jpg.jpg | clean | pre_install | GO | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| siemens-1le0001-1ab4-2-1fa4_01.jpg.jpg | clean | substitution | GO | CANT_MATCH | abstained | model_matches_submittal no data (expected -, found not read) |
| siemens-1le0001-1ab4-2-1fa4_01.jpg.jpg | wrong_room | pre_install | HOLD | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| siemens-1le0001-1ab4-2-1fa4_01.jpg.jpg | wrong_rating | substitution | DEVIATES | CANT_MATCH | abstained | model_matches_submittal no data (expected -, found not read) |
| siemens-1le0001-1ab4-2-1fa4_01.jpg.jpg | unapproved | pre_install | HOLD | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| siemens-1le0001-1ab4-2-1fa4_01.jpg.jpg | no_po_line | pre_install | HOLD | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| siemens-1le0001-1ab4-2-1fa4_01.jpg.jpg | approved_suffix | pre_install | GO | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| siemens-1le0001-1ab4-2-1fa4_01.jpg.jpg | approved_suffix | substitution | GO | CANT_MATCH | abstained | model_matches_submittal no data (expected -, found not read) |
| siemens-1le1001db322fa4_01.jpg | clean | pre_install | GO | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| siemens-1le1001db322fa4_01.jpg | clean | substitution | GO | CANT_MATCH | abstained | model_matches_submittal no data (expected -, found not read) |
| siemens-1le1001db322fa4_01.jpg | wrong_room | pre_install | HOLD | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| siemens-1le1001db322fa4_01.jpg | wrong_rating | substitution | DEVIATES | CANT_MATCH | abstained | model_matches_submittal no data (expected -, found not read) |
| siemens-1le1001db322fa4_01.jpg | unapproved | pre_install | HOLD | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| siemens-1le1001db322fa4_01.jpg | no_po_line | pre_install | HOLD | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| siemens-1le1001db322fa4_01.jpg | approved_suffix | pre_install | GO | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| siemens-1le1001db322fa4_01.jpg | approved_suffix | substitution | GO | CANT_MATCH | abstained | model_matches_submittal no data (expected -, found not read) |
| toshiba-ras-107sav-e3_01.jpg | clean | pre_install | GO | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| toshiba-ras-107sav-e3_01.jpg | clean | substitution | GO | CANT_MATCH | abstained | model_matches_submittal no data (expected -, found not read) |
| toshiba-ras-107sav-e3_01.jpg | wrong_room | pre_install | HOLD | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| toshiba-ras-107sav-e3_01.jpg | wrong_rating | substitution | DEVIATES | CANT_MATCH | abstained | model_matches_submittal no data (expected -, found not read) |
| toshiba-ras-107sav-e3_01.jpg | unapproved | pre_install | HOLD | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| toshiba-ras-107sav-e3_01.jpg | no_po_line | pre_install | HOLD | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| toshiba-ras-107sav-e3_01.jpg | approved_suffix | pre_install | GO | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| toshiba-ras-107sav-e3_01.jpg | approved_suffix | substitution | GO | CANT_MATCH | abstained | model_matches_submittal no data (expected -, found not read) |
| trane-rtac-3504_01.jpg | clean | pre_install | GO | CANT_MATCH | abstained_ok | model_in_schedule no data (expected -, found not read) |
| trane-rtac-3504_01.jpg | clean | substitution | GO | CANT_MATCH | abstained_ok | model_matches_submittal no data (expected -, found not read) |
| trane-rtac-3504_01.jpg | wrong_room | pre_install | HOLD | CANT_MATCH | abstained_ok | model_in_schedule no data (expected -, found not read) |
| trane-rtac-3504_01.jpg | wrong_rating | substitution | DEVIATES | CANT_MATCH | abstained_ok | model_matches_submittal no data (expected -, found not read) |
| trane-rtac-3504_01.jpg | unapproved | pre_install | HOLD | CANT_MATCH | abstained_ok | model_in_schedule no data (expected -, found not read) |
| trane-rtac-3504_01.jpg | no_po_line | pre_install | HOLD | CANT_MATCH | abstained_ok | model_in_schedule no data (expected -, found not read) |
| trane-rtac-3504_01.jpg | approved_suffix | pre_install | GO | CANT_MATCH | abstained_ok | model_in_schedule no data (expected -, found not read) |
| trane-rtac-3504_01.jpg | approved_suffix | substitution | GO | CANT_MATCH | abstained_ok | model_matches_submittal no data (expected -, found not read) |
