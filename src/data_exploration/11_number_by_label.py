"""Show how the Number column (packets per window) is distributed within each label.

Rows with a missing Label (cut-off last rows) are excluded. Raw files are never modified.

Run from the project root:  python src/data_exploration/11_number_by_label.py
"""
from pathlib import Path

import pandas as pd

files = sorted(Path("data/raw").glob("Merged*.csv"))
OUT_FILE = Path("reports/number_by_label.csv")

BINS = [0, 9, 10, 99, 100, float("inf")]
NAMES = ["1-9", "10", "11-99", "100", "over 100"]

parts = []
for path in files:
    df = pd.read_csv(path, usecols=["Label", "Number"])
    df = df[df["Label"].notna()]
    bucket = pd.cut(df["Number"], bins=BINS, labels=NAMES)
    counts = pd.crosstab(df["Label"], bucket).reindex(columns=NAMES, fill_value=0)
    parts.append(counts)
    print(f"checked {path.name}")

counts = pd.concat(parts).groupby(level=0).sum()
pct = counts.div(counts.sum(axis=1), axis=0).mul(100).round(1)
pct = pct.sort_values("100", ascending=False)

print("\nPercent of each label's rows by Number bucket (sorted by share with Number = 100):")
print(pct.to_string())

OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
counts.loc[pct.index].rename_axis("Label").to_csv(OUT_FILE, lineterminator="\n")
print(f"\nCounts saved to {OUT_FILE}")