# Project Decisions Log

Decisions made so far, with the reason. Student 2 confirmation is not recorded here; add it when received.

| # | Decision | Status | Reason / consequence |
|---|---|---|---|
| 1 | Classification objective: multiclass (not binary) | Decided by Student 1 | Matches the project direction in the brief. Base label is the 34-class `Label`; the 8-class `Family` column (benign + 7 categories, `src/preprocessing/label_mapping.py`) is in the prepared data so either setup can be used. Which variant Student 2 trains on: to confirm |
| 2 | Remove duplicate rows before the train/test split. Duplicate = same Label and same values in the 34 model-input columns, compared as float32 | APPLIED | 24,317,191 duplicates removed; 20,701,050 rows remain. The definition was tightened after the leakage check found shared rows under the first definition (see `cleaning_report.md`, section 4). Raw files untouched |
| 3 | Column `Number`: Option C, one dataset with two feature lists (all features / all features except `Number`) | APPLIED | `Number` (packets per window) almost identifies the label group (10 vs 100). The prepared data holds one copy; `bundle["feature_sets_out"]` lists the columns of both sets. Possibly Tot sum and the four `_count` columns carry the same signal; untested |
| 4 | Conflicting rows (same inputs, different labels): KEEP all, document the accuracy ceiling | APPLIED | 1,290,199 rows (6.23%) are in conflict; about 692,145 errors are unavoidable, so accuracy on all cleaned rows cannot exceed about 96.66%. About 99.5% of conflicts are in seven DoS/DDoS flood classes |
| 5 | Redundant columns (IPv, LLC = 1 - ARP; Tot size = AVG; Variance = Std squared) | APPLIED | Kept in the cleaned files, excluded from the model input (`features.py`). ARP, AVG and Std are kept |
| 6 | The nine truncated last rows (Label missing) | APPLIED | Dropped (9 rows) |
| 7 | 991 infinite Rate values | APPLIED | Dropped; no class lost more than 0.04% |
| 8 | 670 rows with missing Std and Variance (all Number = 1) | APPLIED (no effect) | The "fill with 0" rule filled 0 rows: none of the 670 was left after decision 7 (inference: they were part of the 991) |
| 9 | 2 negative IAT rows | APPLIED | Dropped |
| 10 | Demonstration: dataset demo with labeled held-out test rows (not a realistic unlabeled-traffic demo) | Decided by Student 1 | The model reads averaged window features, so unlabeled live traffic would need a feature extractor that reproduces the dataset authors' method, which is outside this project. The same test file works without its Label column |
| 11 | Split: 80% train / 20% test, stratified by the 34-class Label, seed 42 | APPLIED | Matches the paper's split. Train 16,560,841 rows, test 4,140,209; every class at 20% in both sets. Saved files keep source-file order: shuffle at training time |
| 12 | Encoding and scaling: Protocol Type one-hot encoded (6 values seen in training; unseen values encode as all zeros); 34 numeric columns scaled with StandardScaler; both fitted on TRAINING rows only | APPLIED | Saved as `models/preprocessor.joblib` (scikit-learn 1.6.1). Verified: scaler means equal the means of the training rows only, test columns are not standardized, no row appears in both sets |

## Notes
- Duplicates are judged without `Number`, so rows that differ only in `Number` count as duplicates.
- De-duplication keeps the first occurrence in file order, so later files are thinner than earlier ones.
- Conflicting input vectors survive de-duplication once per label they carry.
- Untested ideas for Student 2: whether Tot sum and the count columns leak window size; whether dropping `Number` changes accuracy much.
