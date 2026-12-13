# Cleaning Report (Stage 4)

Script: `src/preprocessing/01_clean_dataset.py`. Verification: `src/preprocessing/02_verify_cleaning.py`.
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
| 5 | Drop exact duplicates (same 39 features and Label; first occurrence kept) | 21,005,150 | 24,013,091 |

Final: 21,005,150 rows, 39 feature columns + Label. Per-label counts at every step: `cleaning_counts_by_label.csv`.

## 2. What was changed and why
1. **Missing Label (9 rows).** The last line of Merged42, 44, 46, 47, 48, 49, 50, 51 and 52 stops mid-row, so its label and several features are missing. The rows are unusable. The truncation itself is a data-quality issue in the source (see `dataset_documentation.md`, 4b).
2. **Infinite Rate (991 rows).** Models and scalers cannot use infinity. Filling would mean inventing a value, and the cause is unexplained for most of these rows (only 311 have IAT = 0). No class lost more than 0.04% of its rows.
3. **Negative IAT (2 rows).** A time difference below zero is invalid and the true value is unknown. One row each in DDOS-UDP_FLOOD and DOS-UDP_FLOOD.
4. **Missing Std and Variance (670 rows in the raw data).** The script fills these with 0, on the reasoning that the spread of a single value is 0 (all affected rows have Number = 1). That rule filled 0 rows, because none of the 670 was left after step 2. Inference: they were part of the 991 infinite-Rate rows. This has not been verified directly.
5. **Exact duplicates (24,013,091 rows).** Removed so identical rows cannot appear on both sides of a train/test split, which would overstate test performance. Duplicates were judged on the 39 final feature values plus the label, after steps 1 to 4. The count differs slightly from the earlier EDA figure (24,013,505) because that figure included the invalid rows; we did not verify this explanation row by row.

## 3. What was deliberately NOT changed
- **No columns were dropped.** The four redundant columns (IPv, LLC, Tot size, Variance) are excluded only when building the model input in Stage 5.
- **No values were scaled or encoded.** That belongs to Stage 5/6 and must be fitted on training data only.
- **No train/test split yet** (Stage 6).
- **Conflicting rows were kept** (decision 4).

## 4. Class balance after cleaning
- BENIGN: 1,047,308 rows (4.99% of the cleaned data; 2.3% before).
- Largest class DDOS-UDP_FLOOD 1,964,152 rows; smallest UPLOADING_ATTACK 1,196 rows; ratio about 1,640 to 1 (about 5,800 to 1 before).
- Rare classes lost almost nothing in cleaning (UPLOADING_ATTACK, DDOS-SLOWLORIS, SQLINJECTION lost no duplicates). Flood classes lost the most: DDOS-ICMP_FLOOD kept 1,907,561 of 6,893,196 rows.
- Imbalance remains large. How to handle it (class weights, resampling) is a modelling choice for Student 2.

## 5. Remaining conflicts and the accuracy ceiling
- After de-duplication, 1,152,562 rows (5.49%) share their exact feature values with a row of a different label. About 99.5% are in seven DoS/DDoS flood classes; BENIGN has 855.
- For a model that gives one label per feature vector, at least 622,737 rows (2.96%) cannot be classified correctly, so accuracy on this data cannot exceed about **97.04%**. This is computed over all cleaned rows before any split, so a real test set will differ a little; it is a guide, not an exact limit.
- The ceiling is higher in the 8-class setup for DoS/DDoS pairs within the same family only if they are merged; DoS and DDoS stay separate categories in the paper's grouping, so most of these conflicts remain there too.

## 6. Verification (`cleaning_verification.csv`)
The cleaned Parquet files were read back from disk and checked: 63 files; same 40 columns in raw order; all features float64; total rows 21,005,150; no missing, no infinite and no negative IAT values; rows per label match `cleaning_counts_by_label.csv`; no exact duplicates remain (independent recount). 9 of 9 checks passed.

## 7. Things to know before using the cleaned data
- De-duplication keeps the first occurrence in file order, so later files have lost more rows (Merged01 keeps 544,929 rows, Merged51 only 92,135). Do not split by file; shuffle all rows.
- Rows that differ only in `Number` are not duplicates of each other, so near-duplicates may remain when `Number` is excluded.
- Load the cleaned data with pandas:

      import pandas as pd
      from pathlib import Path
      df = pd.concat(pd.read_parquet(p) for p in sorted(Path("data/interim/cleaned").glob("*.parquet")))

  This needs roughly 7 GB of memory (21 million rows x 40 columns of 8 bytes, plus overhead). Student 2 can load fewer columns with `columns=[...]`.
- To regenerate the cleaned data: run `python src/preprocessing/01_clean_dataset.py` (about 25 minutes), then `python src/preprocessing/02_verify_cleaning.py`.