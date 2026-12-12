"""Check that all raw CSV files share the same columns and clean labels.

Run from the project root:  python src/data_exploration/02_check_schema.py
"""
from pathlib import Path

import pandas as pd

RAW_DIR = Path("data/raw")
OUT_FILE = Path("reports/label_counts.csv")

files = sorted(RAW_DIR.glob("Merged*.csv"))
print(f"Files found: {len(files)}")

reference_columns = None
mismatched = []
label_counts = pd.Series(dtype="int64")
rows_per_file = {}

for path in files:
    columns = list(pd.read_csv(path, nrows=0).columns)
    if reference_columns is None:
        reference_columns = columns
    elif columns != reference_columns:
        mismatched.append(path.name)

    labels = pd.read_csv(path, usecols=["Label"])["Label"]
    rows_per_file[path.name] = len(labels)
    label_counts = label_counts.add(labels.value_counts(), fill_value=0)

label_counts = label_counts.astype("int64").sort_values(ascending=False)

print(f"Columns per file: {len(reference_columns)}")
print(f"Files whose columns differ from the first file: {len(mismatched)}")
for name in mismatched:
    print(f"  MISMATCH: {name}")

print(f"\nTotal rows across files: {sum(rows_per_file.values()):,}")
print(f"Rows with a missing Label: {sum(rows_per_file.values()) - int(label_counts.sum()):,}")
print(f"Distinct labels: {len(label_counts)}")

untidy = [lbl for lbl in label_counts.index if lbl != lbl.strip()]
print(f"Labels with leading/trailing spaces: {len(untidy)}")

OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
label_counts.rename_axis("Label").rename("rows").to_csv(OUT_FILE)
print(f"Label counts saved to {OUT_FILE}")