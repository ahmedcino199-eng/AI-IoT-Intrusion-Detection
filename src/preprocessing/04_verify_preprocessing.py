"""Verify the prepared train/test data and the saved transformer (read-only).

Run from the project root:  python src/preprocessing/04_verify_preprocessing.py
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import sklearn

sys.path.insert(0, str(Path(__file__).parent))
from apply_preprocessing import load_preprocessor, transform
from features import FAMILY, TARGET
from label_mapping import LABEL_TO_FAMILY

OUT_FILE = Path("reports/preprocessing_verification.csv")
bundle = load_preprocessor("models/preprocessor.joblib")
out_cols = bundle["output_columns"]
numeric = bundle["numeric_columns"]
onehot = [c for c in out_cols if c not in numeric]
expected_cols = out_cols + [TARGET, FAMILY]

train_files = sorted(Path("data/processed/train").glob("*.parquet"))
test_files = sorted(Path("data/processed/test").glob("*.parquet"))
cleaned_files = sorted(Path("data/interim/cleaned").glob("*.parquet"))
split = pd.read_csv("reports/split_summary.csv").set_index("Label")
labels = pd.read_csv("reports/label_counts.csv")["Label"].tolist()
code_of = {name: i for i, name in enumerate(labels)}
exp_train, exp_test = int(split["train_rows"].sum()), int(split["test_rows"].sum())
final_rows = int(pd.read_csv("reports/cleaning_summary.csv")["rows_after"].iloc[-1])
is_test = np.load("data/interim/split_is_test.npy")


def scan(files, name):
    n = 0
    s, s2 = np.zeros(len(numeric)), np.zeros(len(numeric))
    r = {"bad_cols": 0, "nonfinite": 0, "bad_family": 0, "bad_onehot": 0}
    by_label = np.zeros(len(labels), dtype=np.int64)
    hashes, codes_list = [], []
    for p in files:
        df = pd.read_parquet(p)
        if list(df.columns) != expected_cols:
            r["bad_cols"] += 1
        r["nonfinite"] += int((~np.isfinite(df[out_cols].to_numpy(dtype="float64"))).sum())
        z = df[numeric].to_numpy(dtype="float64")
        s += z.sum(axis=0)
        s2 += (z ** 2).sum(axis=0)
        r["bad_onehot"] += int((df[onehot].to_numpy(dtype="float64").sum(axis=1) != 1).sum())
        r["bad_family"] += int((df[TARGET].map(LABEL_TO_FAMILY).to_numpy() != df[FAMILY].to_numpy()).sum())
        codes = df[TARGET].map(code_of).to_numpy(dtype=np.uint8)
        by_label += np.bincount(codes, minlength=len(labels))
        hashes.append(pd.util.hash_pandas_object(df[bundle["feature_sets_out"]["without_number"]], index=False).to_numpy())
        codes_list.append(codes)
        n += len(df)
        print(f"{name}: {p.name}")
    mean = s / n
    std = np.sqrt(np.maximum(s2 / n - mean ** 2, 0))
    r.update(n=n, mean=mean, std=std, by_label=by_label,
             hash=np.concatenate(hashes), codes=np.concatenate(codes_list))
    return r


tr, te = scan(train_files, "train"), scan(test_files, "test")

# Independent recomputation of the scaler means from the CLEANED data (training rows only)
train_sum, all_sum = np.zeros(len(numeric)), np.zeros(len(numeric))
n_train = n_all = offset = 0
for p in cleaned_files:
    z = pd.read_parquet(p, columns=numeric).to_numpy(dtype="float64")
    m = len(z)
    in_test = is_test[offset:offset + m]
    offset += m
    train_sum += z[~in_test].sum(axis=0)
    all_sum += z.sum(axis=0)
    n_train += int((~in_test).sum())
    n_all += m
    print(f"recompute means: {p.name}")
train_only_mean, all_rows_mean = train_sum / n_train, all_sum / n_all


def rel(a, b):
    return np.abs(a - b) / np.maximum(np.abs(b), 1e-12)


mean_gap = float(rel(bundle["scaler"].mean_, train_only_mean).max())
gap_vs_all = float(rel(train_only_mean, all_rows_mean).max())


def reproduces(idx):
    p = cleaned_files[idx]
    df = pd.read_parquet(p)
    m = len(df)
    mask = is_test[:m] if idx == 0 else is_test[-m:]
    X = transform(df, bundle)
    tr_df = pd.read_parquet(Path("data/processed/train") / p.name)[out_cols]
    te_df = pd.read_parquet(Path("data/processed/test") / p.name)[out_cols]
    a, b = X[~mask], X[mask]
    return (len(a) == len(tr_df) and len(b) == len(te_df)
            and np.allclose(a.to_numpy(), tr_df.to_numpy(), rtol=1e-6, atol=1e-6)
            and np.allclose(b.to_numpy(), te_df.to_numpy(), rtol=1e-6, atol=1e-6))


reproduced = reproduces(0) and reproduces(len(cleaned_files) - 1)

# Leakage: same (features, label) on both sides; features shared with a different label
K = np.uint64(0x9E3779B97F4A7C15)
train_key = tr["hash"] + tr["codes"].astype(np.uint64) * K
test_key = te["hash"] + te["codes"].astype(np.uint64) * K
shared_pairs = int(np.intersect1d(train_key, test_key).size)
test_features_in_train = int(np.isin(te["hash"], tr["hash"]).sum())
del train_key, test_key

split_ok = (tr["by_label"] == split["train_rows"].reindex(labels).to_numpy()).all() and \
           (te["by_label"] == split["test_rows"].reindex(labels).to_numpy()).all()

checks = [
    ("63 train files and 63 test files", len(train_files) == 63 and len(test_files) == 63,
     f"{len(train_files)} / {len(test_files)}"),
    ("train and test row totals match split_summary.csv", tr["n"] == exp_train and te["n"] == exp_test,
     f"{tr['n']:,} / {te['n']:,}"),
    ("train + test = cleaned row total", tr["n"] + te["n"] == final_rows, f"{tr['n'] + te['n']:,} vs {final_rows:,}"),
    ("saved split marks the same number of test rows", int(is_test.sum()) == te["n"], f"{int(is_test.sum()):,}"),
    ("rows per label match split_summary.csv (train and test)", bool(split_ok), ""),
    ("every file has the expected columns", tr["bad_cols"] + te["bad_cols"] == 0,
     f"{tr['bad_cols'] + te['bad_cols']} files differ"),
    ("no missing or infinite values in prepared features", tr["nonfinite"] + te["nonfinite"] == 0,
     f"{tr['nonfinite'] + te['nonfinite']} found"),
    ("Family column agrees with Label in every row", tr["bad_family"] + te["bad_family"] == 0,
     f"{tr['bad_family'] + te['bad_family']} rows differ"),
    ("exactly one Protocol Type column is 1 in every row", tr["bad_onehot"] + te["bad_onehot"] == 0,
     f"{tr['bad_onehot'] + te['bad_onehot']} rows differ"),
    ("training columns are standardized (mean 0, std 1)",
     float(np.abs(tr["mean"]).max()) < 1e-3 and float(np.abs(tr["std"] - 1).max()) < 1e-3,
     f"max |mean| {np.abs(tr['mean']).max():.2e}, max |std-1| {np.abs(tr['std'] - 1).max():.2e}"),
    ("test columns are NOT forced to mean 0 (scaler not refitted on test)",
     float(np.abs(te["mean"]).max()) > 1e-5,
     f"max |mean| {np.abs(te['mean']).max():.2e}, max |std-1| {np.abs(te['std'] - 1).max():.2e}"),
    ("saved scaler means equal the means of the TRAINING rows only (independent recomputation)",
     mean_gap < 1e-8, f"max relative gap {mean_gap:.2e}; train-only vs all-rows means differ by up to {gap_vs_all:.2e}"),
    ("saved transformer reproduces the written files (first and last file)", bool(reproduced), ""),
    ("scikit-learn version matches the saved transformer", bundle["sklearn_version"] == sklearn.__version__,
     f"saved {bundle['sklearn_version']}, installed {sklearn.__version__}"),
    ("no (features, label) row appears in both train and test", shared_pairs == 0, f"{shared_pairs:,} found"),
]

print("\nVerification results")
for name, ok, detail in checks:
    print(f"  {'PASS' if ok else 'FAIL'}  {name}  ({detail})")
print(f"\nInfo: test rows whose exact feature values also appear in the training set "
      f"(necessarily with a different label): {test_features_in_train:,} "
      f"({100 * test_features_in_train / te['n']:.2f}% of test rows)")

pd.DataFrame(checks, columns=["check", "passed", "detail"]).to_csv(OUT_FILE, index=False, lineterminator="\n")
print("\nALL CHECKS PASSED" if all(c[1] for c in checks) else "\nSOME CHECKS FAILED")
print(f"Saved to {OUT_FILE}")