"""Descriptive statistics (count, mean, std, min, max) for every feature over all raw files.

Rows with a missing Label (cut-off last rows) are excluded. Infinite values and
missing values are excluded from the statistics; infinite cells are counted separately.
Per-file means and spreads are merged with the parallel (Chan) algorithm, which gives
the same result as loading all rows at once. Std uses divisor n.
Raw files are never modified.

Run from the project root:  python src/data_exploration/12_descriptive_statistics.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

files = sorted(Path("data/raw").glob("Merged*.csv"))
OUT_FILE = Path("reports/descriptive_statistics.csv")

n = mean = m2 = mn = mx = inf_total = None

for path in files:
    df = pd.read_csv(path)
    df = df[df["Label"].notna()]
    feats = df.drop(columns="Label").astype("float64")
    inf_here = np.isinf(feats).sum()
    feats = feats.replace([np.inf, -np.inf], np.nan)

    n_b = feats.count().astype("float64")
    mean_b = feats.mean().fillna(0.0)
    m2_b = (feats.var(ddof=0) * n_b).fillna(0.0)
    mn_b, mx_b = feats.min(), feats.max()

    if n is None:
        n, mean, m2, mn, mx, inf_total = n_b, mean_b, m2_b, mn_b, mx_b, inf_here
    else:
        total = n + n_b
        delta = mean_b - mean
        mean = mean + (delta * n_b / total).fillna(0.0)
        m2 = m2 + m2_b + (delta ** 2 * n * n_b / total).fillna(0.0)
        n = total
        mn = np.minimum(mn, mn_b)
        mx = np.maximum(mx, mx_b)
        inf_total = inf_total + inf_here
    print(f"checked {path.name}")

stats = pd.DataFrame({
    "count": n.astype("int64"),
    "mean": mean,
    "std": np.sqrt(m2 / n),
    "min": mn,
    "max": mx,
    "inf_cells_excluded": inf_total.astype("int64"),
})

pd.set_option("display.float_format", "{:.6g}".format)
pd.set_option("display.width", 200)
print("\nDescriptive statistics (all labelled rows):")
print(stats.to_string())

OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
stats.rename_axis("feature").to_csv(OUT_FILE, lineterminator="\n")
print(f"\nSaved to {OUT_FILE}")