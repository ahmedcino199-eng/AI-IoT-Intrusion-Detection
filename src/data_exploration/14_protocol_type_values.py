"""List the distinct Protocol Type values in the cleaned data and which labels use them.

Reads only data/interim/cleaned/. Nothing is modified.

Run from the project root:  python src/data_exploration/14_protocol_type_values.py
"""
from pathlib import Path

import pandas as pd

OUT_FILE = Path("reports/protocol_type_by_label.csv")
total = None

for path in sorted(Path("data/interim/cleaned").glob("*.parquet")):
    df = pd.read_parquet(path, columns=["Protocol Type", "Label"])
    table = pd.crosstab(df["Label"], df["Protocol Type"])
    total = table if total is None else total.add(table, fill_value=0)
    print(f"read {path.name}")

total = total.fillna(0).astype("int64")
total.columns = [f"type_{int(c)}" for c in total.columns]

print("\nRows per Protocol Type value:")
print(total.sum().to_string())
print("\nRows per label and Protocol Type value:")
print(total.to_string())

OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
total.rename_axis("Label").to_csv(OUT_FILE, lineterminator="\n")
print(f"\nSaved to {OUT_FILE}")