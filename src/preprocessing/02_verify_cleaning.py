"""Verify the cleaned files in data/interim/cleaned/ by reading them back from disk.

Checks file count, columns, dtypes, row total, missing/infinite/negative values,
per-label counts and absence of exact duplicates. Nothing is modified.

Run from the project root:  python src/preprocessing/02_verify_cleaning.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

CLEAN_DIR = Path("data/interim/cleaned")
OUT_FILE = Path("reports/cleaning_verification.csv")

files = sorted(CLEAN_DIR.glob("Merged*.parquet"))
labels = pd.read_csv("reports/label_counts.csv")["Label"].tolist()
code_of = {name: i for i, name in enumerate(labels)}
raw_header = list(pd.read_csv("data/raw/Merged01.csv", nrows=0).columns)

expected_rows = int(pd.read_csv("reports/cleaning_summary.csv")["rows_after"].iloc[-1])
expected_by_label = (pd.read_csv("reports/cleaning_counts_by_label.csv")
                     .set_index("Label")["final_rows"].reindex(labels).to_numpy())

total = 0
bad_columns, non_float = [], []
n_nan = n_inf = n_neg_iat = 0
by_label = np.zeros(len(labels), dtype=np.int64)
hash_parts, lab_parts = [], []

for path in files:
    df = pd.read_parquet(path)
    total += len(df)
    if list(df.columns) != raw_header:
        bad_columns.append(path.name)
    feats = df.drop(columns="Label")
    if any(dt != "float64" for dt in feats.dtypes):
        non_float.append(path.name)
    arr = feats.to_numpy(dtype="float64")
    n_nan += int(np.isnan(arr).sum())
    n_inf += int(np.isinf(arr).sum())
    n_neg_iat += int((feats["IAT"] < 0).sum())

    codes = df["Label"].map(code_of)
    if codes.isna().any():
        raise ValueError(f"{path.name}: unknown label found")
    codes = codes.to_numpy(dtype=np.uint8)
    by_label += np.bincount(codes, minlength=len(labels))
    hash_parts.append(pd.util.hash_pandas_object(feats + 0.0, index=False).to_numpy())
    lab_parts.append(codes)
    print(f"read {path.name}")

h = np.concatenate(hash_parts)
lab = np.concatenate(lab_parts)
del hash_parts, lab_parts
order = np.lexsort((lab, h))
h, lab = h[order], lab[order]
duplicates_left = int(((h[1:] == h[:-1]) & (lab[1:] == lab[:-1])).sum())

mismatched_labels = [labels[i] for i in np.flatnonzero(by_label != expected_by_label)]

checks = [
    ("63 cleaned files present", len(files) == 63, f"{len(files)} files"),
    ("all files have the 40 raw columns in the same order", not bad_columns, f"{len(bad_columns)} files differ"),
    ("all 39 feature columns are float64", not non_float, f"{len(non_float)} files differ"),
    ("total rows equal the cleaning summary", total == expected_rows, f"{total:,} vs expected {expected_rows:,}"),
    ("no missing values in features", n_nan == 0, f"{n_nan:,} found"),
    ("no infinite values in features", n_inf == 0, f"{n_inf:,} found"),
    ("no negative IAT", n_neg_iat == 0, f"{n_neg_iat:,} found"),
    ("rows per label match cleaning_counts_by_label.csv", not mismatched_labels, f"{len(mismatched_labels)} labels differ"),
    ("no exact duplicates remain (same features and label)", duplicates_left == 0, f"{duplicates_left:,} found"),
]

print("\nVerification results")
for name, ok, detail in checks:
    print(f"  {'PASS' if ok else 'FAIL'}  {name}  ({detail})")

pd.DataFrame(checks, columns=["check", "passed", "detail"]).to_csv(
    OUT_FILE, index=False, lineterminator="\n")
print("\nALL CHECKS PASSED" if all(ok for _, ok, _ in checks) else "\nSOME CHECKS FAILED")
print(f"Saved to {OUT_FILE}")