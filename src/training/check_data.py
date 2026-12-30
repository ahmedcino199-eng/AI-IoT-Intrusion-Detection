"""Phase 1: verify the prepared data, create the split, and audit leakage.

    python src/training/check_data.py --data /path/to/data/processed
Writes outputs/splits/split.npz and outputs/audit/audit.json. Trains no project model.
"""
import argparse
import json
import platform

import numpy as np
import pandas as pd
import sklearn
from sklearn.tree import DecisionTreeClassifier

from common import (CAP, LABELS, ROOT, SEED, SPLIT_FILE, VAL_FRACTION, data_files,
                    feature_sets, load_preprocessor, load_rows, make_split, read_codes)

ap = argparse.ArgumentParser()
ap.add_argument("--data", default=str(ROOT / "data" / "processed"))
ap.add_argument("--cap", type=int, default=CAP)
args = ap.parse_args()

sets = feature_sets()
result = {"python": platform.python_version(), "sklearn": sklearn.__version__,
          "numpy": np.__version__, "pandas": pd.__version__,
          "seed": SEED, "val_fraction": VAL_FRACTION, "cap": args.cap, "checks": {}}


def check(name, ok, detail=""):
    result["checks"][name] = bool(ok)
    print("PASS" if ok else "FAIL", name, detail)


train_files, test_files = data_files(args.data, "train"), data_files(args.data, "test")
check("63 train and 63 test files", len(train_files) == 63 and len(test_files) == 63,
      f"({len(train_files)}, {len(test_files)})")

codes = read_codes(train_files)
test_codes = read_codes(test_files)
summary = pd.read_csv(ROOT / "reports" / "split_summary.csv").set_index("Label").reindex(LABELS)
for name, c, col in [("train", codes, "train_rows"), ("test", test_codes, "test_rows")]:
    counts = np.bincount(c, minlength=len(LABELS))
    check(f"{name} rows per label match split_summary.csv",
          np.array_equal(counts, summary[col].to_numpy()), f"({len(c):,} rows)")

is_val, is_fit = make_split(codes, cap=args.cap)
check("training sample and validation do not overlap", not (is_val & is_fit).any())
SPLIT_FILE.parent.mkdir(parents=True, exist_ok=True)
np.savez_compressed(SPLIT_FILE, is_val=is_val, is_fit=is_fit)
result["fit_rows"], result["val_rows"] = int(is_fit.sum()), int(is_val.sum())
result["smallest_val_class"] = int(np.bincount(codes[is_val], minlength=len(LABELS)).min())
print(f"training sample {is_fit.sum():,} rows, validation {is_val.sum():,} rows, "
      f"about {is_fit.sum() * len(sets['with_number']) * 4 / 1e9:.2f} GB for the training matrix")

# ---- Shared feature vectors (counts only; nothing is tuned on the test set) ----
MIX = np.uint64(0x9E3779B97F4A7C15)


def hashes(files, columns, c):
    """Hash of each feature vector, and of each (vector, label) pair."""
    h = np.concatenate([pd.util.hash_pandas_object(
        pd.read_parquet(p, columns=columns), index=False).to_numpy() for p in files])
    return h, h ^ ((c.astype(np.uint64) + np.uint64(1)) * MIX)


result["shared_vectors"] = {}
for name, cols in sets.items():
    h, pair = hashes(train_files, cols, codes)
    th, tpair = hashes(test_files, cols, test_codes)
    row = {}
    for part, ref_h, ref_pair, q_h, q_pair in [
            ("val_vs_train", h[~is_val], pair[~is_val], h[is_val], pair[is_val]),
            ("test_vs_train", h, pair, th, tpair)]:
        same = np.isin(q_pair, ref_pair)
        seen = np.isin(q_h, ref_h)
        row[part] = {"same_label_share": float(same.mean()),
                     "only_other_label_share": float((seen & ~same).mean())}
    result["shared_vectors"][name] = row
    print(name, row)
    del h, pair, th, tpair

# ---- Window size: how much of Number is still visible without it? ----
bundle = load_preprocessor(ROOT / "models" / "preprocessor.joblib")
numeric, scaler = bundle["numeric_columns"], bundle["scaler"]
rng = np.random.default_rng(SEED)


def subsample(mask, n):
    idx = np.flatnonzero(mask)
    out = np.zeros(len(mask), dtype=bool)
    out[rng.choice(idx, min(n, len(idx)), replace=False)] = True
    return out


columns = sets["with_number"]
A, _ = load_rows(train_files, subsample(is_fit, 200_000), columns)
B, _ = load_rows(train_files, subsample(is_val, 200_000), columns)


def original(X, name):
    i = numeric.index(name)
    return X[:, columns.index(name)] * scaler.scale_[i] + scaler.mean_[i]


ratio = original(B, "Tot sum") / np.maximum(original(B, "AVG"), 1e-9)
result["tot_sum_over_avg_equals_number"] = float(
    (np.abs(ratio - original(B, "Number")) < 0.5).mean())
print("Tot sum / AVG equals Number in", result["tot_sum_over_avg_equals_number"], "of rows")

big_a, big_b = original(A, "Number") > 55, original(B, "Number") > 55
result["predict_large_window"] = {"majority": float(max(big_b.mean(), 1 - big_b.mean()))}
for name in ["without_number", "no_window"]:
    idx = [columns.index(c) for c in sets[name]]
    tree = DecisionTreeClassifier(max_depth=8, random_state=SEED).fit(A[:, idx], big_a)
    result["predict_large_window"][name] = float(tree.score(B[:, idx], big_b))
print("accuracy at guessing the window size:", result["predict_large_window"])

out = ROOT / "outputs" / "audit"
out.mkdir(parents=True, exist_ok=True)
(out / "audit.json").write_text(json.dumps(result, indent=2))
print("saved", out / "audit.json")
