"""Inspect the rows with infinite Rate or missing Std/Variance in all raw files.

Shows which labels these rows belong to, whether the Std and Variance gaps are the
same rows, and checks two guesses about their cause. Raw files are never modified.

Run from the project root:  python src/data_exploration/04_inspect_problem_rows.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

RAW_DIR = Path("data/raw")
OUT_FILE = Path("reports/problem_rows_by_label.csv")

inf_parts, nan_parts = [], []
total_by_label = pd.Series(dtype="int64")

for path in sorted(RAW_DIR.glob("Merged*.csv")):
    df = pd.read_csv(path)
    df = df[df["Label"].notna()]  # drop the cut-off last rows, in memory only
    total_by_label = total_by_label.add(df["Label"].value_counts(), fill_value=0)

    inf_parts.append(df.loc[df["Rate"] == np.inf, ["Label", "Rate", "IAT", "Number"]])
    nan_parts.append(df.loc[df["Std"].isna() | df["Variance"].isna(),
                            ["Label", "Std", "Variance", "Number"]])
    print(f"checked {path.name}")

inf_rows = pd.concat(inf_parts)
nan_rows = pd.concat(nan_parts)
total_by_label = total_by_label.astype("int64")

print(f"\nRows with Rate = +inf: {len(inf_rows):,}")
print(f"Rows with missing Std or Variance: {len(nan_rows):,}")

# Guess 1: the Std and Variance gaps are the same rows
both = (nan_rows["Std"].isna() & nan_rows["Variance"].isna()).sum()
print(f"  of these, Std AND Variance both missing: {both:,}")

# Guess 2: infinite Rate comes from a zero inter-arrival time (IAT)
print(f"\nInfinite-Rate rows where IAT == 0: {(inf_rows['IAT'] == 0).sum():,} of {len(inf_rows):,}")
print("Number values in infinite-Rate rows:", sorted(inf_rows["Number"].unique())[:10])
print("Number values in missing-Std rows:  ", sorted(nan_rows["Number"].unique())[:10])

# Which labels are affected, and how much of each class
report = pd.DataFrame({
    "total_rows": total_by_label,
    "inf_rate_rows": inf_rows["Label"].value_counts(),
    "missing_std_var_rows": nan_rows["Label"].value_counts(),
}).fillna(0).astype("int64")
report["pct_of_class_affected"] = (
    100 * (report["inf_rate_rows"] + report["missing_std_var_rows"]) / report["total_rows"]
).round(4)
report = report.sort_values("pct_of_class_affected", ascending=False)

affected = report[(report["inf_rate_rows"] > 0) | (report["missing_std_var_rows"] > 0)]
print("\nLabels with affected rows:")
print(affected.to_string())

OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
report.rename_axis("Label").to_csv(OUT_FILE, lineterminator="\n")
print(f"\nSaved to {OUT_FILE}")