"""Create the files the dashboard needs: a labelled sample of TEST rows and the input schema.

Outputs:
  data/sample/dashboard_sample_test.csv   about 100 test rows per label (40 columns, original values)
  models/input_schema.json                what an uploaded file must contain
Rows come only from the test split (data/interim/split_is_test.npy), never from training rows.

Run from the project root:  python src/preprocessing/06_make_dashboard_files.py
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from apply_preprocessing import load_preprocessor
from features import ALL_FEATURES, TARGET
from label_mapping import FAMILIES, LABEL_TO_FAMILY

PER_LABEL, SEED = 100, 42
bundle = load_preprocessor("models/preprocessor.joblib")
is_test = np.load("data/interim/split_is_test.npy")
split = pd.read_csv("reports/split_summary.csv").set_index("Label")
labels = pd.read_csv("reports/label_counts.csv")["Label"].tolist()
files = sorted(Path("data/interim/cleaned").glob("*.parquet"))

# chance of keeping each test row, so every label contributes about PER_LABEL rows
keep_prob = (PER_LABEL / split["test_rows"]).clip(upper=1.0)

rng = np.random.default_rng(SEED)
parts, offset = [], 0
for p in files:
    df = pd.read_parquet(p)
    m = len(df)
    test_rows = df[is_test[offset:offset + m]]
    offset += m
    p_row = test_rows[TARGET].map(keep_prob).to_numpy()
    parts.append(test_rows[rng.random(len(test_rows)) < p_row])
    print(f"sampled {p.name}")
assert offset == len(is_test), "split file does not match the cleaned files"

sample = pd.concat(parts, ignore_index=True)
sample = sample.iloc[rng.permutation(len(sample))].reset_index(drop=True)
assert sample[TARGET].nunique() == len(labels), "a label is missing from the sample"

out_dir = Path("data/sample")
out_dir.mkdir(parents=True, exist_ok=True)
sample[ALL_FEATURES + [TARGET]].to_csv(out_dir / "dashboard_sample_test.csv", index=False, lineterminator="\n")

required = bundle["numeric_columns"] + bundle["categorical_columns"]
schema = {
    "purpose": "What an uploaded CSV must contain for apply_preprocessing.transform(df, bundle).",
    "required_input_columns": required,
    "numeric_columns": bundle["numeric_columns"],
    "categorical_columns": bundle["categorical_columns"],
    "protocol_type_values_seen_in_training": bundle["protocol_types_seen_in_training"],
    "optional_columns": [c for c in ALL_FEATURES if c not in required] + [TARGET],
    "rules": [
        "Values must be original (unscaled), as in data/sample/dashboard_sample_test.csv.",
        "No missing and no infinite values in the required columns (transform raises ValueError).",
        "Drop rows with infinite Rate or negative IAT before calling transform, as the cleaning step did.",
        "An unseen Protocol Type value becomes all zeros instead of an error.",
        "Extra columns, including Label, are ignored.",
    ],
    "output_columns_with_number": bundle["feature_sets_out"]["with_number"],
    "output_columns_without_number": bundle["feature_sets_out"]["without_number"],
    "labels": labels,
    "families": FAMILIES,
    "label_to_family": LABEL_TO_FAMILY,
    "sklearn_version": bundle["sklearn_version"],
}
with open("models/input_schema.json", "w") as f:
    json.dump(schema, f, indent=2)

per_label = sample[TARGET].value_counts()
print(f"\nSample: {len(sample):,} rows, {per_label.size} labels "
      f"(min {per_label.min()}, max {per_label.max()} rows per label)")
print("Saved data/sample/dashboard_sample_test.csv and models/input_schema.json")