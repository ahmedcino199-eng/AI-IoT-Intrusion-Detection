"""Diagnose why some (features, label) rows appear in both train and test after preparation.

Compares three representations of every cleaned row:
  1. the 39 original float64 feature columns        (control: duplicates were removed on these)
  2. the 35 model-input columns, original values    (the 4 redundant columns dropped)
  3. the prepared float32 columns                   (what 04_verify_preprocessing.py hashed)
Read-only. Run from the project root:  python src/preprocessing/05_diagnose_shared_rows.py
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from apply_preprocessing import load_preprocessor, transform
from features import ALL_FEATURES, FEATURE_SETS, TARGET

bundle = load_preprocessor("models/preprocessor.joblib")
out_cols = bundle["output_columns"]
model_inputs = FEATURE_SETS["with_number"]
labels = pd.read_csv("reports/label_counts.csv")["Label"].tolist()
code_of = {n: i for i, n in enumerate(labels)}
is_test = np.load("data/interim/split_is_test.npy")
files = sorted(Path("data/interim/cleaned").glob("*.parquet"))

h39, h35, hprep, codes = [], [], [], []
for p in files:
    df = pd.read_parquet(p)
    h39.append(pd.util.hash_pandas_object(df[ALL_FEATURES].astype("float64") + 0.0, index=False).to_numpy())
    h35.append(pd.util.hash_pandas_object(df[model_inputs].astype("float64") + 0.0, index=False).to_numpy())
    hprep.append(pd.util.hash_pandas_object(transform(df, bundle)[out_cols], index=False).to_numpy())
    codes.append(df[TARGET].map(code_of).to_numpy(dtype=np.uint64))
    print(f"hashed {p.name}")

codes = np.concatenate(codes)
assert len(codes) == len(is_test), "split file does not match the cleaned files"
K = np.uint64(0x9E3779B97F4A7C15)


def report(name, parts):
    key = np.concatenate(parts) + codes * K
    distinct = np.unique(key).size
    train_keys, test_keys = key[~is_test], key[is_test]
    shared = np.intersect1d(train_keys, test_keys)
    test_rows = int(np.isin(test_keys, shared).sum())
    print(f"\n{name}")
    print(f"  rows: {len(key):,}   distinct (features, label) rows: {distinct:,}   "
          f"extra duplicates: {len(key) - distinct:,}")
    print(f"  (features, label) combinations in BOTH train and test: {shared.size:,}")
    print(f"  test rows affected: {test_rows:,} ({100 * test_rows / int(is_test.sum()):.2f}% of test rows)")


report("1. original 39 columns (control, expect 0 and 0)", h39)
report("2. 35 model-input columns, original values", h35)
report("3. prepared float32 columns (what the verification hashed)", hprep)