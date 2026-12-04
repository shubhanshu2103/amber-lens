# Dataset sources

`labels.csv` is the row-level source of truth. Its `source_url` and `image_url` columns identify the original page and,
when available, a direct image URL.

## What is in the repository

- **45 rows**, one per photo: 30 `tuning` and 15 `heldout`, split by model. All 45 are
  `human_checked=yes`: Vikas checked each label against its photo (#67, #70). Readability: 38 `yes`, 2 `partial`, 5 `no`
  (the blurred test photos).
- **All 45 photos are committed** under `photos/tuning/` and `photos/heldout/`, so the evaluation can be rerun.
- **Licences are uneven.** 11 rows are MIT-licensed (a Hugging Face dataset and blur augmentations of it). The other
  34 have **no redistribution licence recorded**: they are public listing and forum photos kept for evaluation
  only, with the original page in `source_url`. We do not claim rights to them. The repository licence (MIT) covers the
  code, not these photos. If a rights holder asks, remove the row's photo and keep its metadata.
- **No photos of people.** Nameplates, labels and tickets only.
- The `true_verdict` and `planted_problem` columns are intentionally empty: planted problems are applied to in-memory
  copies of the records by `eval/tuning.py`, never written here, and the harness refuses a filled `true_verdict`.

Direct image URLs are filled in where they were verified. Some rows have only a page URL; their `image_url` stays blank
rather than holding an unverified link.

## Sources

| Source in `labels.csv` | Rows | Split | Licence in `labels.csv` | Notes |
| --- | ---: | --- | --- | --- |
| Hugging Face: sergiudanstan/motor-nameplate | 8 | tuning | MIT | MIT, as recorded in `labels.csv`. |
| HOS BV listing | 3 | heldout | none recorded | No redistribution licence recorded; see the row's `source_url`. |
| Hugging Face: sergiudanstan/motor-nameplate (synthetic blur augmentation) | 3 | tuning | MIT | MIT, as recorded in `labels.csv`. |
| CSDG equipment listing | 2 | heldout, tuning | none recorded | No redistribution licence recorded; see the row's `source_url`. |
| MT24 equipment listing | 2 | heldout, tuning | none recorded | No redistribution licence recorded; see the row's `source_url`. |
| OLX seller listing | 2 | tuning | none recorded | No redistribution licence recorded; see the row's `source_url`. |
| Team synthetic blur augmentation | 2 | heldout | none recorded | No redistribution licence recorded; see the row's `source_url`. |
| 100Outlets listing | 1 | tuning | none recorded | No redistribution licence recorded; see the row's `source_url`. |
| ABF Store listing | 1 | tuning | none recorded | No redistribution licence recorded; see the row's `source_url`. |
| Axxa CNC listing | 1 | heldout | none recorded | No redistribution licence recorded; see the row's `source_url`. |
| BidSpotter / Aaron Equipment | 1 | tuning | none recorded | No redistribution licence recorded; see the row's `source_url`. |
| BidSpotter / New Mill Capital | 1 | tuning | none recorded | No redistribution licence recorded; see the row's `source_url`. |
| BidSpotter listing | 1 | heldout | none recorded | No redistribution licence recorded; see the row's `source_url`. |
| Bolha listing | 1 | tuning | none recorded | No redistribution licence recorded; see the row's `source_url`. |
| Byggahus forum | 1 | heldout | none recorded | No redistribution licence recorded; see the row's `source_url`. |
| CAE Online listing | 1 | tuning | none recorded | No redistribution licence recorded; see the row's `source_url`. |
| Dawid Gwóźdź machinery listing | 1 | heldout | none recorded | No redistribution licence recorded; see the row's `source_url`. |
| Ersatzteilshop | 1 | tuning | none recorded | No redistribution licence recorded; see the row's `source_url`. |
| F-Uchiyama equipment listing | 1 | tuning | none recorded | No redistribution licence recorded; see the row's `source_url`. |
| HOS BV product sheet (PDF page 2) | 1 | heldout | none recorded | No redistribution licence recorded; see the row's `source_url`. |
| Hong Kong EMSD M&V report | 1 | tuning | none recorded | No redistribution licence recorded; see the row's `source_url`. |
| Platinum International | 1 | tuning | none recorded | No redistribution licence recorded; see the row's `source_url`. |
| Ricardo listing | 1 | heldout | none recorded | No redistribution licence recorded; see the row's `source_url`. |
| SB Industrial Supply | 1 | tuning | none recorded | No redistribution licence recorded; see the row's `source_url`. |
| Shop.app / Bullseye Industrial Sales | 1 | tuning | none recorded | No redistribution licence recorded; see the row's `source_url`. |
| TruckScout24 listing | 1 | tuning | none recorded | No redistribution licence recorded; see the row's `source_url`. |
| W Power Products listing | 1 | tuning | none recorded | No redistribution licence recorded; see the row's `source_url`. |
| Yahoo! Auctions Japan | 1 | heldout | none recorded | No redistribution licence recorded; see the row's `source_url`. |
| Yahoo! Shopping Japan | 1 | tuning | none recorded | No redistribution licence recorded; see the row's `source_url`. |
| iBid Machinery listing | 1 | heldout | none recorded | No redistribution licence recorded; see the row's `source_url`. |
