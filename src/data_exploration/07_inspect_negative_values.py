"""Count negative values in every feature, and inspect rows with negative IAT.

Rows with a missing Label (cut-off last rows) are excluded in memory.
Raw files are never modified.

Run from the project root:  python src/data_exploration/07_inspect_negative_values.py
"""
from pathlib import Path

import pandas as pd

files = sorted(Path("data/raw").glob("Merged*.csv"))
OUT_FILE = Path("reports/negative_iat_by_label.csv")

neg_per_col = None
total_by_label = pd.Series(dtype="int64")
neg_by_label = pd.Series(dtype="int64")
neg_number = pd.Series(dtype="int64")
neg_count = 0
neg_min = 0.0

for path in files:
    df = pd.read_csv(path)
    df = df[df["Label"].notna()]
    features = df.drop(columns="Label")

    neg = (features < 0).sum()
    neg_per_col = neg if neg_per_col is None else neg_per_col.add(neg, fill_value=0)

    total_by_label = total_by_label.add(df["Label"].value_counts(), fill_value=0)
    bad = df[df["IAT"] < 0]
    if len(bad):
        neg_count += len(bad)
        neg_min = min(neg_min, float(bad["IAT"].min()))
        neg_by_label = neg_by_label.add(bad["Label"].value_counts(), fill_value=0)
        neg_number = neg_number.add(bad["Number"].value_counts(), fill_value=0)
    print(f"checked {path.name}")

neg_per_col = neg_per_col.astype("int64")
print("\nNegative cells per column (columns with none are not listed):")
listed = neg_per_col[neg_per_col > 0]
print(listed.to_string() if len(listed) else "  none")

print(f"\nRows with negative IAT: {neg_count:,}   (most negative value: {neg_min:.6g})")

report = pd.DataFrame({
    "total_rows": total_by_label.astype("int64"),
    "negative_iat_rows": neg_by_label,
}).fillna(0).astype("int64")
report["pct_of_class"] = (100 * report["negative_iat_rows"] / report["total_rows"]).round(4)
report = report.sort_values("negative_iat_rows", ascending=False)

print("\nLabels with negative IAT rows:")
shown = report[report["negative_iat_rows"] > 0]
print(shown.to_string() if len(shown) else "  none")

print("\nNumber values among negative-IAT rows (top 10):")
print(neg_number.astype("int64").sort_values(ascending=False).head(10).to_string()
      if len(neg_number) else "  none")

OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
report.rename_axis("Label").to_csv(OUT_FILE, lineterminator="\n")
print(f"\nSaved to {OUT_FILE}")