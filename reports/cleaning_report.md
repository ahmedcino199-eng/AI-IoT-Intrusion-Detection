# Cleaning Report (Stage 4)

Scripts: `src/preprocessing/01_clean_dataset.py` (cleaning), `02_verify_cleaning.py` (verification).
Input: `data/raw/Merged01.csv` ... `Merged63.csv` (never modified). Output: `data/interim/cleaned/Merged01.parquet` ... `Merged63.parquet` (not in Git).
Every decision and its reason is in `reports/decisions.md`. "Inference" marks a statement that is our interpretation, not a measurement.

## 1. Before and after
| Step | Rule | Rows after | Rows removed |
|---|---|---|---|
| 0 | Raw rows (all 63 files) | 45,019,243 | |
| 1 | Drop rows with a missing Label | 45,019,234 | 9 |
| 2 | Drop rows where Rate is +infinity | 45,018,243 | 991 |
| 3 | Drop rows where IAT is negative | 45,018,241 | 2 |
| 4 | Fill missing Std and Variance with 0 | 45,018,241 | 0 (see 2.4) |
| 5 | Drop duplicates (same Label and same values in the 34 model-input columns, compared as float32; first occurrence kept) | 20,701,050 | 24,317,191 |

Final: 20,701,050 rows, 39 feature columns + Label. Per-label counts at every step: `cleaning_counts_by_label.csv`.

## 2. What was changed and why
1. **Missing Label (9 rows).** The last line of Merged42, 44, 46, 47, 48, 49, 50, 51 and 52 stops mid-row, so its label and several features are missing. The rows are unusable. The truncation is a data-quality issue in the source (see `dataset_documentation.md`, 4b).
2. **Infinite Rate (991 rows).** Models and scalers cannot use infinity. Filling would mean inventing a value, and the cause is unexplained for most of these rows (only 311 have IAT = 0). No class lost more than 0.04% of its rows.
3. **Negative IAT (2 rows).** A time difference below zero is invalid and the true value is unknown. One row each in DDOS-UDP_FLOOD and DOS-UDP_FLOOD.
4. **Missing Std and Variance (670 rows in the raw data).** The script fills these with 0 (the spread of a single value is 0; all affected rows have Number = 1). That rule filled 0 rows, because none of the 670 was left after step 2. Inference: they were part of the 991 infinite-Rate rows. Not verified directly.
5. **Duplicates (24,317,191 rows).** Removed so identical rows cannot appear on both sides of a train/test split, which would overstate test performance. Two rows are duplicates when they have the same Label and the same values in the 34 model-input columns (all features except IPv, LLC, Tot size, Variance and Number), compared as float32. This is the strictest definition a model could see, so it covers both feature sets (with and without `Number`).

## 3. What was deliberately NOT changed
- **No columns were dropped** from the cleaned files. The four redundant columns and (optionally) `Number` are left out only when building the model input (`src/preprocessing/features.py`).
- **No values were scaled or encoded** here. That happens after the split, fitted on training data only (`03_split_and_preprocess.py`).
- **Conflicting rows were kept** (decision 4).

## 4. How the duplicate definition was chosen (leakage check history)
- First version: duplicates were judged on all 39 original float64 columns (24,013,091 removed, 21,005,150 kept). The leakage check on the prepared data then found 71,719 (features, label) combinations in both train and test.
- Diagnosis (`05_diagnose_shared_rows.py`): the 39-column control showed 0 shared rows, so the split and the cleaning were correct. Dropping the four redundant columns created 39,418 extra duplicates, and storing the prepared values as float32 created 304,101. Likely reason (inference): the redundant columns equal their sources only to rounding precision, and float32 merges values that differ far out in the decimals.
- Fix: duplicates are now judged on the 34 model-input columns as float32. After rerunning the pipeline, the leakage check found 0 shared rows.

## 5. Class balance after cleaning
- BENIGN: 1,047,237 rows (5.06%; 2.3% before cleaning).
- Largest class DDOS-ICMP_FLOOD 1,893,531 rows; smallest UPLOADING_ATTACK 1,196 rows; ratio about 1,580 to 1 (about 5,800 to 1 before).
- Imbalance remains large. How to handle it (class weights, resampling) is a modelling choice for Student 2.
- Family sizes (8-class setup) are in `reports/label_mapping.csv` (counts from the first version of the cleaning; the family proportions are essentially unchanged).

## 6. Remaining conflicts and the accuracy ceiling
- 1,290,199 rows (6.23%) share their exact model-input values with a row of a different label. About 99.5% are in seven DoS/DDoS flood classes (DDOS-SYN, DDOS-UDP, DDOS-TCP, DDOS-SYNONYMOUSIP, DOS-SYN, DOS-UDP, DOS-TCP); BENIGN has 922.
- For a model that gives one label per feature vector, at least 692,145 rows (3.34%) cannot be classified correctly, so accuracy on all cleaned rows cannot exceed about **96.66%**. On the test set, 215,157 rows (5.20%) have inputs identical to a training row of a different label. These figures are guides, not exact limits.
- In an 8-class setup most of these conflicts remain, because DoS and DDoS are separate families.

## 7. Verification (`cleaning_verification.csv`)
The cleaned Parquet files were read back from disk and checked: 63 files; same 40 columns in raw order; all features float64; total rows 20,701,050; no missing, no infinite and no negative IAT values; rows per label match `cleaning_counts_by_label.csv`; no exact duplicates remain (independent recount). 9 of 9 checks passed.

## 8. Things to know before using the cleaned data
- De-duplication keeps the first occurrence in file order, so later files have lost more rows (Merged01 keeps 544,705 rows, Merged51 only 90,080). Do not split by file; the prepared train and test files are already split, and training data should be shuffled at training time.
- Load the cleaned data with pandas:

      import pandas as pd
      from pathlib import Path
      df = pd.concat(pd.read_parquet(p) for p in sorted(Path("data/interim/cleaned").glob("*.parquet")))

  This needs roughly 7 GB of memory, more than an 8 GB machine has free. Use `columns=[...]` or read file by file.
- To regenerate: `python src/preprocessing/01_clean_dataset.py` (about 10 minutes), then `02_verify_cleaning.py`.
