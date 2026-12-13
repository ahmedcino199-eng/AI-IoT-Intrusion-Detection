# Project Decisions Log

Decisions made so far, with the reason. "Pending" means not yet decided.
Student 2 confirmation is not recorded here; add it when received.

| # | Decision | Status | Reason / consequence |
|---|---|---|---|
| 1 | Classification objective: multiclass (not binary) | Decided by Student 1 | Matches the project direction in the brief. Base label is the 34-class `Label`. An 8-class family column (benign + 7 categories) will be added in Stage 5 so either setup can be used. Which multiclass variant Student 2 trains on: to confirm |
| 2 | Remove exact duplicate rows (same 39 features and same label) before the train/test split | Decided by Student 1 | 24,013,505 rows (53.34%) are exact duplicates. Keeping them would put identical rows in both train and test and inflate scores. The raw files stay untouched; duplicates are removed only in the cleaned dataset |
| 3 | Column `Number`: Option C, one dataset with two feature lists (all features / all features except `Number`) | Decided by Student 1 | `Number` (packets per window) almost identifies the label group (10 vs 100). Training with and without it shows how much the shortcut helps. Possibly Tot sum and the four `_count` columns carry the same signal; untested |
| 4 | Conflicting rows (same features, different labels): KEEP all, document the accuracy ceiling | Decided by Student 1 | Dropping them would remove most of several flood classes and distort class balance; merging labels would change the objective. Consequence: for identical inputs a model can only be right about one label, so accuracy on the affected classes has a built-in ceiling. The ceiling will be computed on the cleaned, de-duplicated data and reported in the Stage 4 report |
| 5 | Redundant columns (IPv, LLC = 1 - ARP; Tot size = AVG; Variance = Std squared) | PENDING (Stage 4) | Proposed: keep ARP, AVG, Std |
| 6 | The nine truncated last rows (Label missing) | PENDING (Stage 4) | |
| 7 | 991 infinite Rate values | PENDING (Stage 4) | |
| 8 | 670 rows with missing Std and Variance (all Number = 1) | PENDING (Stage 4) | |
| 9 | 2 negative IAT rows | PENDING (Stage 4) | |

## Notes
- Duplicates are identified on all 39 features including `Number`. Rows that differ only in `Number` are not duplicates, so a few near-duplicates may remain in the without-`Number` feature list.
- After de-duplication, class proportions change (for example BENIGN rises from about 2.3% to roughly 5% of rows). The cleaning script will report the exact numbers.
- Conflicts after de-duplication: each (feature vector, label) pair survives once, so conflicting vectors still appear once per label they carry.