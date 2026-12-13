"""Split the cleaned data 80/20 (stratified by Label, seed 42), fit the preprocessing on the
TRAINING rows only, and write the prepared train and test data.

Memory-light: one cleaned file at a time; the full dataset is never held in memory.
Outputs:
  models/preprocessor.joblib          fitted scaler + encoder + column lists
  data/processed/train/*.parquet      prepared training rows (scaled features, Label, Family)
  data/processed/test/*.parquet       prepared test rows (transformed with the TRAINING fit)
  data/interim/split_is_test.npy      the split (True = test row), in cleaned-file row order
  reports/split_summary.csv           rows per label in train and test
  reports/prepared_columns.csv        the prepared feature columns and the two feature sets

Saved files keep the source-file row order; shuffle at training time.

Run from the project root:  python src/preprocessing/03_split_and_preprocess.py
"""
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.preprocessing import OneHotEncoder, StandardScaler

sys.path.insert(0, str(Path(__file__).parent))
from apply_preprocessing import transform
from features import CATEGORICAL, FAMILY, FEATURE_SETS, TARGET, numeric_columns
from label_mapping import LABEL_TO_FAMILY

SEED = 42
TEST_FRACTION = 0.2
CLEAN_DIR = Path("data/interim/cleaned")
OUT_DIR = Path("data/processed")
MODEL_FILE = Path("models/preprocessor.joblib")

files = sorted(CLEAN_DIR.glob("*.parquet"))
labels = pd.read_csv("reports/label_counts.csv")["Label"].tolist()
code_of = {name: i for i, name in enumerate(labels)}
input_columns = FEATURE_SETS["with_number"]
numeric = numeric_columns(input_columns)

# ---------- 1. Stratified split (uses labels only) ----------
sizes, code_parts = [], []
for path in files:
    lab = pd.read_parquet(path, columns=[TARGET])[TARGET]
    code_parts.append(lab.map(code_of).to_numpy(dtype=np.uint8))
    sizes.append(len(lab))
codes = np.concatenate(code_parts)
del code_parts
n = len(codes)

rng = np.random.default_rng(SEED)
is_test = np.zeros(n, dtype=bool)
for c in range(len(labels)):
    idx = np.flatnonzero(codes == c)
    k = int(round(TEST_FRACTION * len(idx)))
    is_test[rng.permutation(idx)[:k]] = True
print(f"split: {n:,} rows -> {int((~is_test).sum()):,} train, {int(is_test.sum()):,} test")

# ---------- 2. Fit the preprocessing on TRAINING rows only ----------
scaler = StandardScaler()
protocol_seen = set()
offset = 0
for path, m in zip(files, sizes):
    in_test = is_test[offset:offset + m]
    offset += m
    df = pd.read_parquet(path, columns=numeric + CATEGORICAL)
    train = df[~in_test]
    scaler.partial_fit(train[numeric].to_numpy(dtype="float64"))
    protocol_seen.update(train[CATEGORICAL[0]].unique().tolist())
    print(f"fit: {path.name}")

categories = np.array(sorted(protocol_seen), dtype="float64").reshape(-1, 1)
encoder = OneHotEncoder(handle_unknown="ignore", sparse_output=False, dtype=np.float32)
encoder.fit(categories)
onehot_names = [f"{CATEGORICAL[0]}_{int(c)}" for c in encoder.categories_[0]]
output_columns = numeric + onehot_names
assert int(scaler.n_samples_seen_) == int((~is_test).sum()), "scaler did not see exactly the training rows"

bundle = {
    "scaler": scaler,
    "encoder": encoder,
    "numeric_columns": numeric,
    "categorical_columns": CATEGORICAL,
    "output_columns": output_columns,
    "feature_sets_out": {
        "with_number": output_columns,
        "without_number": [c for c in output_columns if c != "Number"],
    },
    "sklearn_version": sklearn.__version__,
    "seed": SEED,
    "test_fraction": TEST_FRACTION,
    "train_rows": int((~is_test).sum()),
    "protocol_types_seen_in_training": [int(c) for c in encoder.categories_[0]],
}
MODEL_FILE.parent.mkdir(parents=True, exist_ok=True)
joblib.dump(bundle, MODEL_FILE)
print(f"saved {MODEL_FILE}")

# ---------- 3. Transform and write train and test (same fitted transformer) ----------
(OUT_DIR / "train").mkdir(parents=True, exist_ok=True)
(OUT_DIR / "test").mkdir(parents=True, exist_ok=True)
seen = {int(c) for c in encoder.categories_[0]}
offset = written_train = written_test = unseen_in_test = 0
for path, m in zip(files, sizes):
    in_test = is_test[offset:offset + m]
    offset += m
    df = pd.read_parquet(path)
    X = transform(df, bundle)
    X[TARGET] = df[TARGET].to_numpy()
    X[FAMILY] = df[TARGET].map(LABEL_TO_FAMILY).to_numpy()
    X[~in_test].to_parquet(OUT_DIR / "train" / path.name, index=False)
    X[in_test].to_parquet(OUT_DIR / "test" / path.name, index=False)
    written_train += int((~in_test).sum())
    written_test += int(in_test.sum())
    unseen_in_test += int((~df.loc[in_test, CATEGORICAL[0]].astype(int).isin(seen)).sum())
    print(f"wrote: {path.name}")

assert offset == n and written_train + written_test == n

np.save("data/interim/split_is_test.npy", is_test)

# ---------- 4. Reports ----------
train_counts = np.bincount(codes[~is_test], minlength=len(labels))
test_counts = np.bincount(codes[is_test], minlength=len(labels))
summary = pd.DataFrame({"total": train_counts + test_counts,
                        "train_rows": train_counts, "test_rows": test_counts}, index=labels)
summary["pct_test"] = (100 * summary["test_rows"] / summary["total"]).round(2)
summary = summary.sort_values("total", ascending=False)
summary.rename_axis("Label").to_csv("reports/split_summary.csv", lineterminator="\n")

pd.DataFrame({
    "column": output_columns,
    "kind": ["scaled numeric"] * len(numeric) + ["one-hot Protocol Type"] * len(onehot_names),
    "in_with_number": True,
    "in_without_number": [c != "Number" for c in output_columns],
}).to_csv("reports/prepared_columns.csv", index=False, lineterminator="\n")

print(f"\nTrain rows: {written_train:,}   Test rows: {written_test:,}")
print(f"Protocol Type values seen in training: {bundle['protocol_types_seen_in_training']}")
print(f"Test rows with a Protocol Type value never seen in training (encoded as all zeros): {unseen_in_test}")
print(f"Prepared feature columns: {len(output_columns)} with Number, {len(bundle['feature_sets_out']['without_number'])} without")
print("\nSplit summary (rows per label):")
print(summary.to_string())
print("\nSaved reports/split_summary.csv and reports/prepared_columns.csv")