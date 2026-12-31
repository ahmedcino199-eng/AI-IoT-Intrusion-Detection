"""Check the handover files from a fresh Python process (read-only).

Run from the project root:  python src/preprocessing/07_check_handover.py
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import sklearn

sys.path.insert(0, str(Path(__file__).parent))
from apply_preprocessing import load_preprocessor, transform

bundle = load_preprocessor("models/preprocessor.joblib")
with open("models/input_schema.json") as f:
    schema = json.load(f)
df = pd.read_csv("data/sample/dashboard_sample_test.csv")
required = schema["required_input_columns"]
onehot = [c for c in bundle["output_columns"] if c not in bundle["numeric_columns"]]

checks = []


def add(name, ok, detail=""):
    checks.append((name, bool(ok), detail))


def rejects(bad):
    try:
        transform(bad, bundle)
        return False
    except ValueError:
        return True


add("schema matches the saved transformer",
    required == bundle["numeric_columns"] + bundle["categorical_columns"]
    and schema["output_columns_with_number"] == bundle["feature_sets_out"]["with_number"]
    and schema["output_columns_without_number"] == bundle["feature_sets_out"]["without_number"])
add("scikit-learn version matches the saved transformer",
    bundle["sklearn_version"] == sklearn.__version__, f"{bundle['sklearn_version']} vs {sklearn.__version__}")
add("sample has every required column", set(required) <= set(df.columns), f"{len(df):,} rows")
add("sample labels are all known and all 34 are present",
    set(df["Label"]) <= set(schema["labels"]) and df["Label"].nunique() == len(schema["labels"]),
    f"{df['Label'].nunique()} labels")
add("sample has no missing or infinite values in required columns",
    np.isfinite(df[required].to_numpy(dtype="float64")).all())
add("sample Protocol Type values were all seen in training",
    set(df["Protocol Type"].astype(int)) <= set(schema["protocol_type_values_seen_in_training"]))

for name in ("with_number", "without_number"):
    X = transform(df, bundle, name)
    add(f"transform ({name}) returns the schema's columns in order",
        list(X.columns) == schema[f"output_columns_{name}"], f"shape {X.shape}")
    add(f"transform ({name}) output is finite float32",
        np.isfinite(X.to_numpy()).all() and all(t == "float32" for t in X.dtypes))

X = transform(df, bundle)
manual = (df[bundle["numeric_columns"]].to_numpy(dtype="float64") - bundle["scaler"].mean_) / bundle["scaler"].scale_
add("scaled columns equal (value - training mean) / training std",
    np.allclose(X[bundle["numeric_columns"]].to_numpy(), manual, rtol=1e-4, atol=1e-4))
add("exactly one Protocol Type column is 1 in every row", (X[onehot].sum(axis=1) == 1).all())
add("works without the Label column", len(transform(df.drop(columns=["Label"]), bundle)) == len(df))
add("works with only the required columns", len(transform(df[required], bundle)) == len(df))

add("rejects an upload with a missing required column", rejects(df.drop(columns=["Rate"])))
bad = df.copy()
bad.loc[0, "Rate"] = np.inf
add("rejects an upload with an infinite value", rejects(bad))
bad = df.copy()
bad.loc[0, "Std"] = np.nan
add("rejects an upload with a missing value", rejects(bad))
unseen = df.head(3).copy()
unseen["Protocol Type"] = 99
add("an unseen Protocol Type becomes all zeros instead of an error",
    (transform(unseen, bundle)[onehot].sum(axis=1) == 0).all())

print("Handover verification")
for name, ok, detail in checks:
    print(f"  {'PASS' if ok else 'FAIL'}  {name}  ({detail})")
pd.DataFrame(checks, columns=["check", "passed", "detail"]).to_csv(
    "reports/handover_verification.csv", index=False, lineterminator="\n")
print("\nALL CHECKS PASSED" if all(c[1] for c in checks) else "\nSOME CHECKS FAILED")