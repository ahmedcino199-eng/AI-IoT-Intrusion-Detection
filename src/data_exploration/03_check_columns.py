"""Check suspected redundant columns, infinite values and missing values in all raw files.

Rows whose Label is missing (the cut-off last row of 9 files) are excluded in memory
before checking, so their missing fields are not counted as real missing values.
Raw files are never modified.

Run from the project root:  python src/data_exploration/03_check_columns.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

RAW_DIR = Path("data/raw")
OUT_FILE = Path("reports/column_quality_by_file.csv")
SUSPECT_PAIRS = [("IPv", "LLC"), ("AVG", "Tot size")]

files = sorted(RAW_DIR.glob("Merged*.csv"))
records = []
pos_inf_list, neg_inf_list, nan_list = [], [], []

for path in files:
    df = pd.read_csv(path)
    cut_off = df["Label"].isna()
    n_cut = int(cut_off.sum())
    df = df[~cut_off]
    features = df.drop(columns="Label")

    record = {"file": path.name, "rows_checked": len(df), "cut_off_rows_excluded": n_cut}

    for a, b in SUSPECT_PAIRS:
        differ = ~((df[a] == df[b]) | (df[a].isna() & df[b].isna()))
        record[f"{a}_vs_{b}_differing_rows"] = int(differ.sum())

    pos_inf_list.append((features == np.inf).sum())
    neg_inf_list.append((features == -np.inf).sum())
    nan_list.append(features.isna().sum())
    record["pos_inf_cells"] = int(pos_inf_list[-1].sum())
    record["neg_inf_cells"] = int(neg_inf_list[-1].sum())
    record["missing_cells"] = int(nan_list[-1].sum())

    records.append(record)
    print(f"checked {path.name}")

report = pd.DataFrame(records)
OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
report.to_csv(OUT_FILE, index=False, lineterminator="\n")

print(f"\nRows checked: {report['rows_checked'].sum():,}")
print(f"Cut-off rows excluded: {report['cut_off_rows_excluded'].sum()}")

for a, b in SUSPECT_PAIRS:
    col = f"{a}_vs_{b}_differing_rows"
    print(f"\n{a} vs {b}: files where they differ = {(report[col] > 0).sum()} of {len(report)}, "
          f"total differing rows = {report[col].sum():,}")


def show(title, series_list):
    total = pd.concat(series_list, axis=1).sum(axis=1)
    total = total[total > 0]
    print(f"\n{title}:")
    print(total.astype(int).to_string() if len(total) else "  none")


show("+inf cells per column", pos_inf_list)
show("-inf cells per column", neg_inf_list)
show("Missing cells per column", nan_list)
print(f"\nPer-file details saved to {OUT_FILE}")