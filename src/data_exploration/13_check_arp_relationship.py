"""Test whether IPv == 1 - ARP and LLC == 1 - ARP in every labelled row.

Rows with a missing Label are excluded. Raw files are never modified.

Run from the project root:  python src/data_exploration/13_check_arp_relationship.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

files = sorted(Path("data/raw").glob("Merged*.csv"))

rows = 0
bad_ipv = bad_llc = 0
worst = 0.0

for path in files:
    df = pd.read_csv(path, usecols=["ARP", "IPv", "LLC", "Label"])
    df = df[df["Label"].notna()]
    expected = 1.0 - df["ARP"]
    rows += len(df)
    bad_ipv += int((~np.isclose(df["IPv"], expected, rtol=0, atol=1e-9)).sum())
    bad_llc += int((~np.isclose(df["LLC"], expected, rtol=0, atol=1e-9)).sum())
    worst = max(worst, float((df["IPv"] - expected).abs().max()),
                float((df["LLC"] - expected).abs().max()))
    print(f"checked {path.name}")

print(f"\nRows checked: {rows:,}")
print(f"Rows where IPv differs from 1 - ARP (tolerance 1e-9): {bad_ipv:,}")
print(f"Rows where LLC differs from 1 - ARP (tolerance 1e-9): {bad_llc:,}")
print(f"Largest absolute difference seen: {worst:.3g}")