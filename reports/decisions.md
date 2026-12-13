# Project Decisions Log

Decisions made so far, with the reason. Student 2 confirmation is not recorded here; add it when received.

| # | Decision | Status | Reason / consequence |
|---|---|---|---|
| 1 | Classification objective: multiclass (not binary) | Decided by Student 1 | Matches the project direction in the brief. Base label is the 34-class `Label`. An 8-class family column (benign + 7 categories) will be added in Stage 5 so either setup can be used. Which multiclass variant Student 2 trains on: to confirm |
| 2 | Remove exact duplicate rows (same 39 features and same label) before the train/test split | APPLIED | 24,013,091 duplicates removed after the invalid-row rules (first occurrence kept); 21,005,150 rows remain. Raw files untouched; output in `data/interim/cleaned/`. Script: `src/preprocessing/01_clean_dataset.py` |
| 3 | Column `Number`: Option C, one dataset with two feature lists (all features / all features except `Number`) | Decided; applied in Stage 5 | `Number` (packets per window) almost identifies the label group (10 vs 100). Training with and without it shows how much the shortcut helps. Possibly Tot sum and the four `_count` columns carry the same signal; untested |
| 4 | Conflicting rows (same features, different labels): KEEP all, document the accuracy ceiling | APPLIED | After de-duplication, 1,152,562 rows (5.49%) share their features with another label; 622,737 errors are unavoidable for a model that gives one label per feature vector, so the accuracy ceiling is about 97.04% (computed on all cleaned rows before any split). About 99.5% of the conflicting rows are in seven DoS/DDoS flood classes |
| 5 | Redundant columns (IPv, LLC = 1 - ARP; Tot size = AVG; Variance = Std squared) | Decided; applied in Stage 5 | The cleaned files keep all 39 feature columns, so nothing is lost. When building the model input X in Stage 5, exclude IPv, LLC, Tot size and Variance and keep ARP, AVG and Std |
| 6 | The nine truncated last rows (Label missing) | APPLIED | Dropped (9 rows): cut off and unusable |
| 7 | 991 infinite Rate values | APPLIED | Dropped: models and scalers cannot use infinity; no class lost more than 0.04% |
| 8 | 670 rows with missing Std and Variance (all Number = 1) | APPLIED (no effect) | The rule "fill with 0" is in the script, but it filled 0 rows: none of the 670 was left after decision 7, which suggests (not directly verified) that they were part of the 991 infinite-Rate rows |
| 9 | 2 negative IAT rows | APPLIED | Dropped: a negative time difference is invalid and the true value is unknown |

## Cleaning result (`reports/cleaning_summary.csv`, `reports/cleaning_counts_by_label.csv`)
- 45,019,243 raw rows -> 45,019,234 (drop 9) -> 45,018,243 (drop 991) -> 45,018,241 (drop 2) -> 21,005,150 (drop 24,013,091 duplicates).
- Verified by reading the saved files back (`reports/cleaning_verification.csv`): 9 of 9 checks passed.
- Class balance after cleaning: BENIGN is 4.99% of rows. Largest class DDOS-UDP_FLOOD (1,964,152) vs smallest UPLOADING_ATTACK (1,196): about 1,640 to 1.

## Notes
- Duplicates are identified on all 39 features including `Number`. Rows that differ only in `Number` are not duplicates, so a few near-duplicates may remain in the without-`Number` feature list.
- De-duplication keeps the first occurrence in file order, so later files are thinner than earlier ones. File order must not be used for splitting; Stage 6 shuffles all rows.
- Conflicting vectors survive de-duplication once per label they carry.