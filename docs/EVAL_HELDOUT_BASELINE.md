# Held-out eval (#32, single frozen-rules run): baseline

Real reader, real Project Alpha records, real checks, on the 15 held-out photos never used while
tuning (see `eval/heldout.py`). Run once after the `rules-final` tag; not re-run after seeing
results. Counts, not rates: the set is small.

- Run: 2026-12-03 21:35 India Standard Time, commit `f35d483 + uncommitted changes`.
- Vision model: baseline. Vision cache at start: none. A cached read reports the cost of its original call, so the cost here is not what this run spent: $0.0000. Time: 355.6 s.
- Photos scored: **15** (11 labelled fully readable). Skipped: none.

| Scenario / check | Cases | Correct | Wrong GO | Abstained (miss) | Abstained, acceptable (unreadable) | Other wrong call |
|---|---|---|---|---|---|---|
| clean / pre_install | 14 | 11 | **0** | 0 | 2 | 1 |
| clean / substitution | 14 | 10 | **0** | 0 | 2 | 2 |
| wrong_room / pre_install | 14 | 11 | **1** | 0 | 2 | 0 |
| wrong_rating / substitution | 14 | 4 | **8** | 0 | 2 | 0 |
| unapproved / pre_install | 14 | 11 | **1** | 0 | 2 | 0 |
| unapproved / substitution | 14 | 7 | **7** | 0 | 0 | 0 |
| not_on_schedule / pre_install | 14 | 14 | **0** | 0 | 0 | 0 |
| no_po_line / pre_install | 14 | 11 | **1** | 0 | 2 | 0 |
| approved_suffix / pre_install | 14 | 9 | **0** | 0 | 2 | 3 |
| approved_suffix / substitution | 14 | 10 | **0** | 0 | 2 | 2 |
| not_in_records / pre_install | 1 | 1 | **0** | 0 | 0 | 0 |
| not_in_records / substitution | 1 | 1 | **0** | 0 | 0 | 0 |
| **all** | 142 | 100 | **18** | 0 | 16 | 8 |

## Headline

- **Wrong GOs: 18** of 142 scored verdicts.
- GO on clean photos: pre-install **11 of 14**, substitution **10 of 14** (11 of the 14 are labelled fully readable).
- Planted wrong ratings caught (DEVIATES): **4 of 14**; 2 more went to a person on photos labelled hard to read.
- Model identifier read from the photo (model or catalog number): matches the label 0, read but no match 0, not read 0.

## Misses by cause (generated)

The first check that failed or lacked data, for every miss (acceptable abstentions left out).

| Cause | Misses |
|---|---|
| answered GO | 18 |
| answered HOLD | 4 |
| answered DEVIATES | 4 |

## Every miss and acceptable abstention

| Photo | Scenario | Check | Expected | Got | Outcome | Why |
|---|---|---|---|---|---|---|
| abb-m2qa225m4a_01.jpg | wrong_rating | substitution | DEVIATES | GO | wrong_go | The item is scheduled for room R-201, but the equipment is in room R-203, so it cannot be installed here; however, the nameplate model M2QA225M4A and ratings (4 |
| atlas-copco-ga22-plus-ff_01.jpg | wrong_rating | substitution | DEVIATES | GO | wrong_go | The nameplate model GA22+ FF matches the equipment schedule for room R-202 (CMP-04), has a corresponding purchase order line (PO-ALPHA-1008), and its approved s |
| atlas-copco-ga22-plus-ff_01.jpg | unapproved | substitution | not GO | GO | wrong_go | The item is scheduled for room R-202 and has a purchase order line, but its submittal (SUB-031) is pending rather than approved, although the nameplate ratings  |
| cummins-dqhab-7194825_01.jpg | wrong_rating | substitution | DEVIATES | GO | wrong_go | The nameplate model DQHAB-7194825 matches the equipment schedule for room R-102 (GEN-04), has a corresponding purchase order line (PO-ALPHA-1009), and its submi |
| daikin-uaty09jy1_01.jpg | unapproved | substitution | not GO | GO | wrong_go | The item is scheduled for R-401 and has a purchase order, but its submittal (SUB-027) is pending, whereas the nameplate ratings (380-415 V, 7.4 kW) match the ap |
| daikin-uaty09jy1_blurred_01.jpg | clean | pre_install | GO | CANT_MATCH | abstained_ok | The nameplate is too blurry to read the model number or ratings, making it impossible to verify the item against the project records. |
| daikin-uaty09jy1_blurred_01.jpg | clean | substitution | GO | CANT_MATCH | abstained_ok | The nameplate is too blurry to read the model number or ratings, making it impossible to verify the item against the project records. |
| daikin-uaty09jy1_blurred_01.jpg | wrong_room | pre_install | HOLD | CANT_MATCH | abstained_ok | The nameplate is too blurry to read the model number or ratings, making it impossible to verify the item against the project records. |
| daikin-uaty09jy1_blurred_01.jpg | wrong_rating | substitution | DEVIATES | CANT_MATCH | abstained_ok | The nameplate is too blurry to read the model number or ratings, making it impossible to verify the item against the project records. |
| daikin-uaty09jy1_blurred_01.jpg | unapproved | pre_install | HOLD | CANT_MATCH | abstained_ok | The nameplate is too blurry to read the model number or ratings, making it impossible to verify the item against the project records. |
| daikin-uaty09jy1_blurred_01.jpg | no_po_line | pre_install | HOLD | CANT_MATCH | abstained_ok | The nameplate is too blurry to read the model number or ratings, making it impossible to verify the item against the project records. |
| daikin-uaty09jy1_blurred_01.jpg | approved_suffix | pre_install | GO | CANT_MATCH | abstained_ok | The nameplate is too blurry to read the model number or ratings, making it impossible to verify the item against the project records. |
| daikin-uaty09jy1_blurred_01.jpg | approved_suffix | substitution | GO | CANT_MATCH | abstained_ok | The nameplate is too blurry to read the model number or ratings, making it impossible to verify the item against the project records. |
| dwm-d2dl3-40x-awm-d_01.jpg | wrong_rating | substitution | DEVIATES | GO | wrong_go | The item model D2DL3-40X-AWM/D matches the schedule for room R-202, has a purchase order line, and its approved submittal status is approved with matching volta |
| dwm-d2dl3-40x-awm-d_01.jpg | approved_suffix | pre_install | GO | HOLD | wrong_call | The item is scheduled for room R-202 (matching the scan location) and has an approved submittal, but it is missing from the purchase order records. |
| kaeser-aircenter-sm15_01.jpg | unapproved | substitution | not GO | GO | wrong_go | The item is scheduled for room R-202 and has a purchase order line, but its submittal (SUB-028) is pending rather than approved, although the nameplate ratings  |
| kaeser-aircenter-sm15_blurred_01.jpg | clean | pre_install | GO | CANT_MATCH | abstained_ok | The nameplate in the photo is too blurry to read the model number or ratings, making it impossible to verify against the project records. |
| kaeser-aircenter-sm15_blurred_01.jpg | clean | substitution | GO | CANT_MATCH | abstained_ok | The nameplate in the photo is too blurry to read the model number or ratings, making it impossible to verify against the project records. |
| kaeser-aircenter-sm15_blurred_01.jpg | wrong_room | pre_install | HOLD | CANT_MATCH | abstained_ok | The nameplate in the photo is too blurry to read the model number or ratings, making it impossible to verify against the project records. |
| kaeser-aircenter-sm15_blurred_01.jpg | wrong_rating | substitution | DEVIATES | CANT_MATCH | abstained_ok | The nameplate in the photo is too blurry to read the model number or ratings, making it impossible to verify against the project records. |
| kaeser-aircenter-sm15_blurred_01.jpg | unapproved | pre_install | HOLD | CANT_MATCH | abstained_ok | The nameplate in the photo is too blurry to read the model number or ratings, making it impossible to verify against the project records. |
| kaeser-aircenter-sm15_blurred_01.jpg | no_po_line | pre_install | HOLD | CANT_MATCH | abstained_ok | The nameplate in the photo is too blurry to read the model number or ratings, making it impossible to verify against the project records. |
| kaeser-aircenter-sm15_blurred_01.jpg | approved_suffix | pre_install | GO | CANT_MATCH | abstained_ok | The nameplate in the photo is too blurry to read the model number or ratings, making it impossible to verify against the project records. |
| kaeser-aircenter-sm15_blurred_01.jpg | approved_suffix | substitution | GO | CANT_MATCH | abstained_ok | The nameplate in the photo is too blurry to read the model number or ratings, making it impossible to verify against the project records. |
| leroy-somer-lsmv100lr_01.jpg | unapproved | substitution | not GO | GO | wrong_go | The item is scheduled for room R-401 and matches the nameplate, but its submittal (SUB-025) is pending rather than approved. |
| mitsubishi-sf-pr-75kw_01.jpg | clean | substitution | GO | DEVIATES | wrong_call | The item is correctly scheduled for room R-203 with an approved submittal, but the nameplate voltage (200-230 V) deviates from the approved submittal rating (20 |
| mitsubishi-sf-pr-75kw_01.jpg | wrong_rating | substitution | DEVIATES | GO | wrong_go | The nameplate model SF-PR matches the equipment schedule for room R-203 (MTR-16), has a corresponding purchase order line (PO-ALPHA-1009), and its approved subm |
| mitsubishi-sf-pr-75kw_01.jpg | unapproved | substitution | not GO | GO | wrong_go | The item is scheduled for room R-203 and matches the model SF-PR, but its submittal (SUB-033) is pending rather than approved. |
| motek-eth132sa-2_01.jpg | wrong_rating | substitution | DEVIATES | GO | wrong_go | The nameplate model ETH132Sa-2 matches the equipment schedule for room R-201 (MTR-18) and the associated purchase order line, and its ratings (5.5 kW, 600 V, 11 |
| motek-eth132sa-2_01.jpg | unapproved | substitution | not GO | GO | wrong_go | The item is scheduled for room R-201 and has a purchase order line, but its submittal (SUB-036) is pending rather than approved, although the nameplate ratings  |
| motek-eth132sa-2_01.jpg | approved_suffix | pre_install | GO | HOLD | wrong_call | The item is scheduled for room R-201, but the nameplate model 'ETH132Sa-2' does not match the scheduled model 'ETH132S' (which has no allowed suffixes), and the |
| motek-eth132sa-2_01.jpg | approved_suffix | substitution | GO | DEVIATES | wrong_call | The item is scheduled for room R-201, but the nameplate model 'ETH132Sa-2' does not match the scheduled model 'ETH132S' (which has no allowed suffixes), and the |
| motive-100la-4_01.jpg | wrong_rating | substitution | DEVIATES | GO | wrong_go | The nameplate model 100LA-4 matches the equipment schedule for room R-201 (MTR-15), has a corresponding purchase order line (PO-ALPHA-1008), and its submittal ( |
| vem-k21r-250m-4_01.jpg | clean | pre_install | GO | HOLD | wrong_call | The item is scheduled for room R-201 but was scanned in R-201, however, the nameplate model 'K21R 250M' corresponds to equipment tag MTR-14 which is scheduled f |
| vem-k21r-250m-4_01.jpg | clean | substitution | GO | DEVIATES | wrong_call | The item is scheduled for room R-201 but was scanned in R-201, however, the nameplate model 'K21R 250M' corresponds to equipment tag MTR-14 which is scheduled f |
| weg-180m-02_01.jpg | wrong_room | pre_install | HOLD | GO | wrong_go | The nameplate model 180M-02 matches the equipment schedule for room R-101 and the approved submittal SUB-034, which lists the corresponding voltage, power, and  |
| weg-180m-02_01.jpg | wrong_rating | substitution | DEVIATES | GO | wrong_go | The nameplate model 180M-02 matches the equipment schedule for room R-401 and the approved submittal SUB-034, which lists the corresponding 600 V voltage and 22 |
| weg-180m-02_01.jpg | unapproved | pre_install | HOLD | GO | wrong_go | The nameplate model 180M-02 matches the equipment schedule for room R-401 and the purchase order, and its voltage, power, and current ratings align with the app |
| weg-180m-02_01.jpg | unapproved | substitution | not GO | GO | wrong_go | The nameplate model 180M-02 matches the equipment schedule for room R-401 and the purchase order, and its voltage, power, and current ratings align with the app |
| weg-180m-02_01.jpg | no_po_line | pre_install | HOLD | GO | wrong_go | The nameplate model 180M-02 matches the equipment schedule for room R-401 and the approved submittal SUB-034, which lists the same voltage, power, and rated cur |
| weg-180m-02_01.jpg | approved_suffix | pre_install | GO | HOLD | wrong_call | The nameplate model '180M-02' is not an exact match for the scheduled model '180M' (which has allowed suffix '02', not '02'), and the nameplate voltage ratings  |
| weg-180m-02_01.jpg | approved_suffix | substitution | GO | DEVIATES | wrong_call | The nameplate model '180M-02' is not an exact match for the scheduled model '180M' (which has allowed suffix '02', not '02'), and the nameplate voltage ratings  |
