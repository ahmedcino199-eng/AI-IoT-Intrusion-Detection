"""Verify, over all raw files, which feature columns are numeric and which hold only whole numbers.

Rows with a missing Label (cut-off last rows) are excluded in memory.
Infinite and missing values are ignored for the whole-number test.
Raw files are never modified.

Run from the project root:  python src/data_exploration/08_verify_dtypes.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

files = sorted(Path("data/raw").glob("Merged*.csv"))
OUT_FILE = Path("reports/column_types_verified.csv")

non_numeric_files = []
non_whole = None
rows_total = 0

for path in files:
    df = pd.read_csv(path)
    df = df[df["Label"].notna()]
    rows_total += len(df)
    feats = df.drop(columns="Label")

    bad = [c for c in feats.columns if not pd.api.types.is_numeric_dtype(feats[c])]
    if bad:
        non_numeric_files.append((path.name, bad))
        feats = feats.apply(pd.to_numeric, errors="coerce")

    vals = feats.replace([np.inf, -np.inf], np.nan)
    count = (((vals % 1) != 0) & vals.notna()).sum()
    non_whole = count if non_whole is None else non_whole.add(count, fill_value=0)
    print(f"checked {path.name}")

non_whole = non_whole.astype("int64")
report = pd.DataFrame({
    "whole_numbers_only": non_whole == 0,
    "cells_with_decimals": non_whole,
})

print(f"\nRows checked: {rows_total:,}")
print(f"Files where a feature column was not read as numeric: {len(non_numeric_files)}")
for name, cols in non_numeric_files:
    print(f"  {name}: {cols}")

print("\nColumns that hold ONLY whole numbers (in every row):")
print(", ".join(report.index[report["whole_numbers_only"]]) or "none")
print("\nColumns with decimal values (count of cells with decimals):")
print(report[~report["whole_numbers_only"]]["cells_with_decimals"].to_string())

OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
report.rename_axis("column").to_csv(OUT_FILE, lineterminator="\n")
print(f"\nSaved to {OUT_FILE}")