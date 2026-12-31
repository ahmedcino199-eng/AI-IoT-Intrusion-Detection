"""Verify two hypotheses on all raw files: Variance == Std**2, and the scale of IAT.

Rows with a missing Label (cut-off last rows) are excluded in memory.
Raw files are never modified.

Run from the project root:  python src/data_exploration/06_verify_hypotheses.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

files = sorted(Path("data/raw").glob("Merged*.csv"))

rows_total = 0
pairs_checked = 0
pairs_differing = 0
max_rel_diff = 0.0

iat_min, iat_max = np.inf, -np.inf
iat_sum, iat_count, iat_zero = 0.0, 0, 0

for path in files:
    df = pd.read_csv(path, usecols=["Std", "Variance", "IAT", "Label"])
    df = df[df["Label"].notna()]
    rows_total += len(df)

    both = df.dropna(subset=["Std", "Variance"])
    squared = both["Std"] ** 2
    close = np.isclose(both["Variance"], squared, rtol=1e-6, atol=1e-9)
    pairs_checked += len(both)
    pairs_differing += int((~close).sum())
    if (~close).any():
        diff = (both["Variance"] - squared).abs() / np.maximum(squared.abs(), 1e-12)
        max_rel_diff = max(max_rel_diff, float(diff[~close].max()))

    iat = df["IAT"].replace([np.inf, -np.inf], np.nan).dropna()
    iat_min = min(iat_min, float(iat.min()))
    iat_max = max(iat_max, float(iat.max()))
    iat_sum += float(iat.sum())
    iat_count += len(iat)
    iat_zero += int((iat == 0).sum())
    print(f"checked {path.name}")

print(f"\nRows checked: {rows_total:,}")
print("\n--- Variance vs Std squared ---")
print(f"Rows with both values present: {pairs_checked:,}")
print(f"Rows where Variance differs from Std**2 (rtol 1e-6): {pairs_differing:,}")
print(f"Largest relative difference among differing rows: {max_rel_diff:.6g}")

print("\n--- IAT ---")
print(f"Min: {iat_min:.6g}   Max: {iat_max:.6g}   Mean: {iat_sum / iat_count:.6g}")
print(f"Rows with IAT exactly 0: {iat_zero:,} ({100 * iat_zero / iat_count:.2f}%)")