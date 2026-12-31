# Data Preparation Pipeline: CICIoT2023 (Student 1)

Turns the raw CICIoT2023 CSV files into clean, split and preprocessed data, plus the saved transformer, so models can be trained without repeating any preprocessing. Everything is reproducible from the scripts. Reports and decisions are in `reports/`.

## 1. Quick start for Student 2

| Item | Where | In Git? |
|---|---|---|
| Fitted preprocessing (scaler, one-hot encoder, column lists) | `models/preprocessor.joblib` | yes |
| Prepared training data (16,560,841 rows) | `data/processed/train/*.parquet` (63 files) | no (size) |
| Prepared test data (4,140,209 rows) | `data/processed/test/*.parquet` (63 files) | no (size) |
| Input schema for uploads | `models/input_schema.json` | yes |
| Small labelled test sample for demos | `data/sample/dashboard_sample_test.csv` | yes |

The prepared data is not in Git because of its size. Copy `data/processed/` from Student 1, or regenerate it (section 4).

Prepared files have 42 columns: 34 scaled numeric features, 6 one-hot `Protocol Type` columns (`Protocol Type_0`, `_1`, `_2`, `_6`, `_17`, `_47`), `Label` (34 classes) and `Family` (8 classes: Benign, DDoS, DoS, Mirai, Recon, Web, BruteForce, Spoofing).

Two feature sets (decision 3): `with_number` (40 columns) and `without_number` (39 columns). `Number` is the number of packets per window. The dataset's authors set it per attack type, and it almost identifies the attack group (10 vs 100), so train and report both ways.

Load the data:

    import sys
    from pathlib import Path
    import pandas as pd
    sys.path.append("src/preprocessing")
    from apply_preprocessing import load_preprocessor

    bundle = load_preprocessor("models/preprocessor.joblib")
    cols = bundle["feature_sets_out"]["without_number"]      # or "with_number"
    train = pd.concat(pd.read_parquet(p) for p in sorted(Path("data/processed/train").glob("*.parquet")))
    X_train, y_train = train[cols], train["Label"]            # use train["Family"] for the 8-class setup

Notes for training:
- Shuffle the training rows. Files keep the source order, and later source files are thinner after de-duplication.
- The scaler and encoder were fitted on the training rows only. Never refit them on test data.
- The data is very imbalanced (largest label about 1,580 times the smallest). Use per-class metrics and consider class weights.
- About 3.3% of rows are unavoidable errors: identical inputs carry different labels, mostly the DoS and DDoS versions of the same flood. Accuracy on all cleaned rows cannot exceed about 96.7%. In the test set, 5.20% of rows have inputs identical to a training row of another label.
- The whole training set takes several GB of memory. Read fewer columns or files if needed (tested on an 8 GB machine, file by file).

## 2. Reusing the transformer (Student 2 and the dashboard)
The same code that prepared the training data is used for uploads. Uploaded rows must hold original (unscaled) values in the cleaned format:

    from apply_preprocessing import load_preprocessor, transform
    bundle = load_preprocessor("models/preprocessor.joblib")
    df = pd.read_csv(uploaded_file)                 # same columns as dashboard_sample_test.csv
    X = transform(df, bundle, "without_number")     # scaled + one-hot, float32, same columns as training
    predictions = model.predict(X)
    # if the file has a Label column, compare predictions with df["Label"]

Rules (also in `models/input_schema.json`):
- Required columns: the 35 in `required_input_columns`. Extra columns, including `Label`, are ignored.
- No missing or infinite values (`transform` raises ValueError). It does not clean data: drop rows with infinite `Rate` or negative `IAT` first, as the cleaning step did.
- A `Protocol Type` value never seen in training becomes all zeros instead of an error.
- Needs scikit-learn 1.6.1, the version recorded in the transformer file.
- `data/sample/dashboard_sample_test.csv`: about 100 rows per label, taken only from the test split (never training rows), original values, 40 columns, shuffled. It is balanced by label, so accuracy on it is not comparable with accuracy on the full test set.
- Only labelled dataset rows are supported (dashboard demo = labelled test rows, decision 10). Live unlabelled traffic would need a feature extractor that reproduces the dataset authors' window features; that is outside this project.

## 3. Key numbers
| Step | Rows |
|---|---|
| Raw (63 files, 9.30 GB, 40 columns, 34 labels) | 45,019,243 |
| After dropping 9 cut-off rows, 991 infinite Rate, 2 negative IAT | 45,018,241 |
| After removing duplicates | 20,701,050 |
| Train / test (80/20, stratified by Label, seed 42) | 16,560,841 / 4,140,209 |

| Family | Labels | Rows after cleaning | Share |
|---|---|---|---|
| DDoS | 12 | 12,136,785 | 58.63% |
| DoS | 4 | 4,035,206 | 19.49% |
| Mirai | 3 | 2,354,321 | 11.37% |
| Benign | 1 | 1,047,237 | 5.06% |
| Recon | 5 | 655,410 | 3.17% |
| Spoofing | 2 | 435,864 | 2.11% |
| Web | 6 | 23,707 | 0.11% |
| BruteForce | 1 | 12,520 | 0.06% |

## 4. Reproducing from scratch
1. Download `Merged01.csv` ... `Merged63.csv` from https://cicresearch.ca/IOTDataset/CIC_IOT_Dataset2023/ (folder `CSV/MERGED_CSV`) into `data/raw/`. Scripted downloads got HTTP 403 in our tests, so use a browser. Nine files (Merged42, 44, 46 to 52) are truncated at the source; that is expected.
2. From the project root:

       python src/preprocessing/01_clean_dataset.py         # cleaning -> data/interim/cleaned/
       python src/preprocessing/02_verify_cleaning.py       # 9 checks
       python src/preprocessing/03_split_and_preprocess.py  # split + fit on train only -> data/processed/, models/
       python src/preprocessing/04_verify_preprocessing.py  # 15 checks, including no leakage
       python src/preprocessing/06_make_dashboard_files.py  # sample file + input schema
       python src/preprocessing/07_check_handover.py        # checks the files above

3. Optional EDA and charts: `src/data_exploration/` (scripts 01 to 13 read the raw files, 14 and 15 the cleaned data). Scripts 09 and 10 need about 2 GB of memory.
4. `src/preprocessing/05_diagnose_shared_rows.py` is the diagnostic that led to the current duplicate definition (`reports/cleaning_report.md`, section 4).

Environment: Python 3.13.5 and the versions in `requirements.txt`. Identical results need the same library versions; other versions were not tested.

## 5. Folder structure
    data/raw/               original CSVs (read-only, not in Git)
    data/interim/           cleaned files and the saved split (not in Git)
    data/processed/         prepared train and test files (not in Git)
    data/sample/            dashboard sample file (in Git)
    models/                 preprocessor.joblib, input_schema.json
    src/preprocessing/      cleaning, split, preprocessing, shared modules (features.py, label_mapping.py, apply_preprocessing.py)
    src/data_exploration/   EDA scripts and the chart script
    reports/                documentation, EDA, cleaning, analysis, decisions and verification results
    outputs/figures/        charts

## 6. Data-quality issues (details: `reports/dataset_documentation.md`, `reports/eda_report.md`, `reports/cleaning_report.md`)
- Nine source files are truncated; each ends in a cut-off row (dropped).
- 53% of raw rows are exact duplicates (removed before the split to prevent leakage).
- 991 rows with infinite `Rate`, 2 with negative `IAT` (dropped).
- Identical inputs with different labels: 6.23% of cleaned rows, mostly DoS vs DDoS floods of the same type (kept; see the accuracy ceiling above).
- Four columns are fully determined by others (IPv, LLC = 1 - ARP; Tot size = AVG; Variance = Std squared). Kept in the cleaned files, excluded from the model input.
- Compared with the paper's Table 3, about 4.3% of rows are missing for 33 of 34 labels, and VulnerabilityScan has about 9.6 times the paper's count. Causes unknown.

## 7. Decisions and open items
All decisions with reasons: `reports/decisions.md` (Student 2 confirmation not yet recorded). Charts: `reports/data_analysis_report.md`.

Not done or untested:
- Whether `Tot sum` and the count columns also carry the window-size signal.
- How much `Number` changes model results (Student 2: train with and without).
- 34-class vs 8-class: to confirm with Student 2.
- The cause of the missing rows and of the VulnerabilityScan difference compared with the paper.