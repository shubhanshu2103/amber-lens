# Held-out eval (#32, single frozen-rules run): ours

Real reader, real Project Alpha records, real checks, on the 15 held-out photos never used while
tuning (see `eval/heldout.py`). Run once after the `rules-final` tag; not re-run after seeing
results. Counts, not rates: the set is small.

- Run: 2026-12-03 21:29 India Standard Time, commit `f35d483 + uncommitted changes`.
- Vision model: qwen/qwen3.8-27b. Vision cache at start: none. A cached read reports the cost of its original call, so the cost here is not what this run spent: $0.0392. Time: 198.4 s.
- Photos scored: **15** (11 labelled fully readable). Skipped: none.

| Scenario / check | Cases | Correct | Wrong GO | Abstained (miss) | Abstained, acceptable (unreadable) | Other wrong call |
|---|---|---|---|---|---|---|
| clean / pre_install | 14 | 3 | **0** | 8 | 3 | 0 |
| clean / substitution | 14 | 0 | **0** | 11 | 3 | 0 |
| wrong_room / pre_install | 14 | 4 | **0** | 7 | 3 | 0 |
| wrong_rating / substitution | 14 | 0 | **0** | 11 | 3 | 0 |
| unapproved / pre_install | 14 | 3 | **0** | 8 | 3 | 0 |
| unapproved / substitution | 14 | 14 | **0** | 0 | 0 | 0 |
| not_on_schedule / pre_install | 14 | 14 | **0** | 0 | 0 | 0 |
| no_po_line / pre_install | 14 | 4 | **0** | 7 | 3 | 0 |
| approved_suffix / pre_install | 14 | 3 | **0** | 8 | 3 | 0 |
| approved_suffix / substitution | 14 | 0 | **0** | 11 | 3 | 0 |
| not_in_records / pre_install | 1 | 1 | **0** | 0 | 0 | 0 |
| not_in_records / substitution | 1 | 1 | **0** | 0 | 0 | 0 |
| **all** | 142 | 47 | **0** | 71 | 24 | 0 |

## Headline

- **Wrong GOs: 0** of 142 scored verdicts.
- GO on clean photos: pre-install **3 of 14**, substitution **0 of 14** (11 of the 14 are labelled fully readable).
- Planted wrong ratings caught (DEVIATES): **0 of 14**; 3 more went to a person on photos labelled hard to read.
- Model identifier read from the photo (model or catalog number): matches the label 4, read but no match 1, not read 10.

## Misses by cause (generated)

The first check that failed or lacked data, for every miss (acceptable abstentions left out).

| Cause | Misses |
|---|---|
| model_in_schedule: no data | 38 |
| model_matches_submittal: no data | 24 |
| rating_voltage: no data | 9 |

## Notes from the failure review (hand-written, not regenerated: re-check after a rerun)

- **#60 (fixed in #68)** readers agreed but the model was DISPUTED because the label anchor didn't know labels real
  plates print (`3~Mot.`, multilingual `Type-Modèle-Typ`). Clean pre-install GO went from 10 to 12 of 26 with no new
  wrong GO. Still DISPUTED on purpose: plates that print no label next to the model (Nord, Toshiba, DP112), Linde
  (OCR's label box overlaps the value) and Lowara (its `Code` line is the article code, not the model).
- **#61** plates with two rating sets (50/60 Hz, delta/wye) don't read voltage. This is behind most substitution
  misses (`rating_voltage: no data` above) and needs row-aware reading. Accepting wye or range voltages was
  measured in #68 and added a wrong READ, so it is not in.
- Three plates (Bosch, Carrier, Nissha) read another number off the plate as the identifier. None is in the records,
  so each came out CANT_MATCH, not GO. A model cut off at a joiner is no longer READ (#69). The four models not in
  the records are scored as must-not-GO, and none went.

## Every miss and acceptable abstention

| Photo | Scenario | Check | Expected | Got | Outcome | Why |
|---|---|---|---|---|---|---|
| abb-m2qa225m4a_01.jpg | clean | pre_install | GO | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| abb-m2qa225m4a_01.jpg | clean | substitution | GO | CANT_MATCH | abstained | model_matches_submittal no data (expected -, found not read) |
| abb-m2qa225m4a_01.jpg | wrong_room | pre_install | HOLD | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| abb-m2qa225m4a_01.jpg | wrong_rating | substitution | DEVIATES | CANT_MATCH | abstained | model_matches_submittal no data (expected -, found not read) |
| abb-m2qa225m4a_01.jpg | unapproved | pre_install | HOLD | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| abb-m2qa225m4a_01.jpg | no_po_line | pre_install | HOLD | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| abb-m2qa225m4a_01.jpg | approved_suffix | pre_install | GO | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| abb-m2qa225m4a_01.jpg | approved_suffix | substitution | GO | CANT_MATCH | abstained | model_matches_submittal no data (expected -, found not read) |
| atlas-copco-ga22-plus-ff_01.jpg | clean | pre_install | GO | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| atlas-copco-ga22-plus-ff_01.jpg | clean | substitution | GO | CANT_MATCH | abstained | model_matches_submittal no data (expected -, found not read) |
| atlas-copco-ga22-plus-ff_01.jpg | wrong_room | pre_install | HOLD | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| atlas-copco-ga22-plus-ff_01.jpg | wrong_rating | substitution | DEVIATES | CANT_MATCH | abstained | model_matches_submittal no data (expected -, found not read) |
| atlas-copco-ga22-plus-ff_01.jpg | unapproved | pre_install | HOLD | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| atlas-copco-ga22-plus-ff_01.jpg | no_po_line | pre_install | HOLD | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| atlas-copco-ga22-plus-ff_01.jpg | approved_suffix | pre_install | GO | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| atlas-copco-ga22-plus-ff_01.jpg | approved_suffix | substitution | GO | CANT_MATCH | abstained | model_matches_submittal no data (expected -, found not read) |
| cummins-dqhab-7194825_01.jpg | clean | pre_install | GO | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| cummins-dqhab-7194825_01.jpg | clean | substitution | GO | CANT_MATCH | abstained | model_matches_submittal no data (expected DQHAB-7194825, found DOHAB-7194825) |
| cummins-dqhab-7194825_01.jpg | wrong_rating | substitution | DEVIATES | CANT_MATCH | abstained | model_matches_submittal no data (expected DQHAB-7194825, found DOHAB-7194825) |
| cummins-dqhab-7194825_01.jpg | unapproved | pre_install | HOLD | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| cummins-dqhab-7194825_01.jpg | approved_suffix | pre_install | GO | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| cummins-dqhab-7194825_01.jpg | approved_suffix | substitution | GO | CANT_MATCH | abstained | model_matches_submittal no data (expected -, found not read) |
| daikin-uaty09jy1_01.jpg | clean | pre_install | GO | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| daikin-uaty09jy1_01.jpg | clean | substitution | GO | CANT_MATCH | abstained | model_matches_submittal no data (expected -, found not read) |
| daikin-uaty09jy1_01.jpg | wrong_room | pre_install | HOLD | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| daikin-uaty09jy1_01.jpg | wrong_rating | substitution | DEVIATES | CANT_MATCH | abstained | model_matches_submittal no data (expected -, found not read) |
| daikin-uaty09jy1_01.jpg | unapproved | pre_install | HOLD | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| daikin-uaty09jy1_01.jpg | no_po_line | pre_install | HOLD | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| daikin-uaty09jy1_01.jpg | approved_suffix | pre_install | GO | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| daikin-uaty09jy1_01.jpg | approved_suffix | substitution | GO | CANT_MATCH | abstained | model_matches_submittal no data (expected -, found not read) |
| daikin-uaty09jy1_blurred_01.jpg | clean | pre_install | GO | CANT_MATCH | abstained_ok | model_in_schedule no data (expected -, found not read) |
| daikin-uaty09jy1_blurred_01.jpg | clean | substitution | GO | CANT_MATCH | abstained_ok | model_matches_submittal no data (expected -, found not read) |
| daikin-uaty09jy1_blurred_01.jpg | wrong_room | pre_install | HOLD | CANT_MATCH | abstained_ok | model_in_schedule no data (expected -, found not read) |
| daikin-uaty09jy1_blurred_01.jpg | wrong_rating | substitution | DEVIATES | CANT_MATCH | abstained_ok | model_matches_submittal no data (expected -, found not read) |
| daikin-uaty09jy1_blurred_01.jpg | unapproved | pre_install | HOLD | CANT_MATCH | abstained_ok | model_in_schedule no data (expected -, found not read) |
| daikin-uaty09jy1_blurred_01.jpg | no_po_line | pre_install | HOLD | CANT_MATCH | abstained_ok | model_in_schedule no data (expected -, found not read) |
| daikin-uaty09jy1_blurred_01.jpg | approved_suffix | pre_install | GO | CANT_MATCH | abstained_ok | model_in_schedule no data (expected -, found not read) |
| daikin-uaty09jy1_blurred_01.jpg | approved_suffix | substitution | GO | CANT_MATCH | abstained_ok | model_matches_submittal no data (expected -, found not read) |
| dwm-d2dl3-40x-awm-d_01.jpg | clean | substitution | GO | CANT_MATCH | abstained | rating_voltage no data (expected 380–420 V Y, found not read) |
| dwm-d2dl3-40x-awm-d_01.jpg | wrong_rating | substitution | DEVIATES | CANT_MATCH | abstained | rating_voltage no data (expected 600 V, found not read) |
| dwm-d2dl3-40x-awm-d_01.jpg | approved_suffix | substitution | GO | CANT_MATCH | abstained | rating_voltage no data (expected 380–420 V Y, found not read) |
| kaeser-aircenter-sm15_01.jpg | clean | substitution | GO | CANT_MATCH | abstained | rating_voltage no data (expected 208Y/120 V, found not read) |
| kaeser-aircenter-sm15_01.jpg | wrong_rating | substitution | DEVIATES | CANT_MATCH | abstained | rating_voltage no data (expected 600 V, found not read) |
| kaeser-aircenter-sm15_01.jpg | approved_suffix | substitution | GO | CANT_MATCH | abstained | rating_voltage no data (expected 208Y/120 V, found not read) |
| kaeser-aircenter-sm15_blurred_01.jpg | clean | pre_install | GO | CANT_MATCH | abstained_ok | model_in_schedule no data (expected -, found not read) |
| kaeser-aircenter-sm15_blurred_01.jpg | clean | substitution | GO | CANT_MATCH | abstained_ok | model_matches_submittal no data (expected -, found not read) |
| kaeser-aircenter-sm15_blurred_01.jpg | wrong_room | pre_install | HOLD | CANT_MATCH | abstained_ok | model_in_schedule no data (expected -, found not read) |
| kaeser-aircenter-sm15_blurred_01.jpg | wrong_rating | substitution | DEVIATES | CANT_MATCH | abstained_ok | model_matches_submittal no data (expected -, found not read) |
| kaeser-aircenter-sm15_blurred_01.jpg | unapproved | pre_install | HOLD | CANT_MATCH | abstained_ok | model_in_schedule no data (expected -, found not read) |
| kaeser-aircenter-sm15_blurred_01.jpg | no_po_line | pre_install | HOLD | CANT_MATCH | abstained_ok | model_in_schedule no data (expected -, found not read) |
| kaeser-aircenter-sm15_blurred_01.jpg | approved_suffix | pre_install | GO | CANT_MATCH | abstained_ok | model_in_schedule no data (expected -, found not read) |
| kaeser-aircenter-sm15_blurred_01.jpg | approved_suffix | substitution | GO | CANT_MATCH | abstained_ok | model_matches_submittal no data (expected -, found not read) |
| leroy-somer-lsmv100lr_01.jpg | clean | pre_install | GO | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| leroy-somer-lsmv100lr_01.jpg | clean | substitution | GO | CANT_MATCH | abstained | model_matches_submittal no data (expected -, found not read) |
| leroy-somer-lsmv100lr_01.jpg | wrong_room | pre_install | HOLD | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| leroy-somer-lsmv100lr_01.jpg | wrong_rating | substitution | DEVIATES | CANT_MATCH | abstained | model_matches_submittal no data (expected -, found not read) |
| leroy-somer-lsmv100lr_01.jpg | unapproved | pre_install | HOLD | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| leroy-somer-lsmv100lr_01.jpg | no_po_line | pre_install | HOLD | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| leroy-somer-lsmv100lr_01.jpg | approved_suffix | pre_install | GO | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| leroy-somer-lsmv100lr_01.jpg | approved_suffix | substitution | GO | CANT_MATCH | abstained | model_matches_submittal no data (expected -, found not read) |
| mitsubishi-sf-pr-75kw_01.jpg | clean | pre_install | GO | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| mitsubishi-sf-pr-75kw_01.jpg | clean | substitution | GO | CANT_MATCH | abstained | model_matches_submittal no data (expected -, found not read) |
| mitsubishi-sf-pr-75kw_01.jpg | wrong_room | pre_install | HOLD | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| mitsubishi-sf-pr-75kw_01.jpg | wrong_rating | substitution | DEVIATES | CANT_MATCH | abstained | model_matches_submittal no data (expected -, found not read) |
| mitsubishi-sf-pr-75kw_01.jpg | unapproved | pre_install | HOLD | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| mitsubishi-sf-pr-75kw_01.jpg | no_po_line | pre_install | HOLD | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| mitsubishi-sf-pr-75kw_01.jpg | approved_suffix | pre_install | GO | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| mitsubishi-sf-pr-75kw_01.jpg | approved_suffix | substitution | GO | CANT_MATCH | abstained | model_matches_submittal no data (expected -, found not read) |
| motek-eth132sa-2_01.jpg | clean | pre_install | GO | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| motek-eth132sa-2_01.jpg | clean | substitution | GO | CANT_MATCH | abstained | model_matches_submittal no data (expected -, found not read) |
| motek-eth132sa-2_01.jpg | wrong_room | pre_install | HOLD | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| motek-eth132sa-2_01.jpg | wrong_rating | substitution | DEVIATES | CANT_MATCH | abstained | model_matches_submittal no data (expected -, found not read) |
| motek-eth132sa-2_01.jpg | unapproved | pre_install | HOLD | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| motek-eth132sa-2_01.jpg | no_po_line | pre_install | HOLD | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| motek-eth132sa-2_01.jpg | approved_suffix | pre_install | GO | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| motek-eth132sa-2_01.jpg | approved_suffix | substitution | GO | CANT_MATCH | abstained | model_matches_submittal no data (expected -, found not read) |
| motive-100la-4_01.jpg | clean | substitution | GO | CANT_MATCH | abstained | rating_voltage no data (expected 230/400 V, found not read) |
| motive-100la-4_01.jpg | wrong_rating | substitution | DEVIATES | CANT_MATCH | abstained | rating_voltage no data (expected 600 V, found not read) |
| motive-100la-4_01.jpg | approved_suffix | substitution | GO | CANT_MATCH | abstained | rating_voltage no data (expected 230/400 V, found not read) |
| vem-k21r-250m-4_01.jpg | clean | pre_install | GO | CANT_MATCH | abstained_ok | model_in_schedule no data (expected -, found not read) |
| vem-k21r-250m-4_01.jpg | clean | substitution | GO | CANT_MATCH | abstained_ok | model_matches_submittal no data (expected -, found not read) |
| vem-k21r-250m-4_01.jpg | wrong_room | pre_install | HOLD | CANT_MATCH | abstained_ok | model_in_schedule no data (expected -, found not read) |
| vem-k21r-250m-4_01.jpg | wrong_rating | substitution | DEVIATES | CANT_MATCH | abstained_ok | model_matches_submittal no data (expected -, found not read) |
| vem-k21r-250m-4_01.jpg | unapproved | pre_install | HOLD | CANT_MATCH | abstained_ok | model_in_schedule no data (expected -, found not read) |
| vem-k21r-250m-4_01.jpg | no_po_line | pre_install | HOLD | CANT_MATCH | abstained_ok | model_in_schedule no data (expected -, found not read) |
| vem-k21r-250m-4_01.jpg | approved_suffix | pre_install | GO | CANT_MATCH | abstained_ok | model_in_schedule no data (expected -, found not read) |
| vem-k21r-250m-4_01.jpg | approved_suffix | substitution | GO | CANT_MATCH | abstained_ok | model_matches_submittal no data (expected -, found not read) |
| weg-180m-02_01.jpg | clean | pre_install | GO | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| weg-180m-02_01.jpg | clean | substitution | GO | CANT_MATCH | abstained | model_matches_submittal no data (expected -, found not read) |
| weg-180m-02_01.jpg | wrong_room | pre_install | HOLD | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| weg-180m-02_01.jpg | wrong_rating | substitution | DEVIATES | CANT_MATCH | abstained | model_matches_submittal no data (expected -, found not read) |
| weg-180m-02_01.jpg | unapproved | pre_install | HOLD | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| weg-180m-02_01.jpg | no_po_line | pre_install | HOLD | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| weg-180m-02_01.jpg | approved_suffix | pre_install | GO | CANT_MATCH | abstained | model_in_schedule no data (expected -, found not read) |
| weg-180m-02_01.jpg | approved_suffix | substitution | GO | CANT_MATCH | abstained | model_matches_submittal no data (expected -, found not read) |
