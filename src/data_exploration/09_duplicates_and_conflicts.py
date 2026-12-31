"""Count exact duplicate rows and label conflicts across all raw files.

Each row's 39 feature values are reduced to a 64-bit hash, so only hashes and
label codes are kept in memory. Rows with a missing Label (cut-off last rows)
are excluded. Raw files are never modified.

Exact duplicate: same features AND same label as an earlier row.
Conflict: same features appearing with 2 or more different labels.

Run from the project root:  python src/data_exploration/09_duplicates_and_conflicts.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

files = sorted(Path("data/raw").glob("Merged*.csv"))
OUT_FILE = Path("reports/duplicates_by_label.csv")

labels = pd.read_csv("reports/label_counts.csv")["Label"].tolist()
code_of = {name: i for i, name in enumerate(labels)}

hash_parts, label_parts = [], []
for path in files:
    df = pd.read_csv(path)
    df = df[df["Label"].notna()]
    # Same numeric value must give the same hash whatever dtype pandas chose per file;
    # "+ 0.0" turns -0.0 into 0.0 for the same reason.
    feats = df.drop(columns="Label").astype("float64") + 0.0
    hash_parts.append(pd.util.hash_pandas_object(feats, index=False).to_numpy())
    label_parts.append(df["Label"].map(code_of).to_numpy(dtype=np.uint8))
    print(f"hashed {path.name}")

h = np.concatenate(hash_parts)
lab = np.concatenate(label_parts)
del hash_parts, label_parts
n = len(h)

order = np.lexsort((lab, h))
h, lab = h[order], lab[order]
del order

same_hash = h[1:] == h[:-1]
same_pair = same_hash & (lab[1:] == lab[:-1])

is_dup = np.r_[False, same_pair]                 # repeats an earlier identical row
group_id = np.cumsum(np.r_[True, ~same_hash]) - 1  # one id per distinct feature vector
pair_start = np.r_[True, ~same_pair]               # first row of each (features, label)
labels_per_group = np.bincount(group_id, weights=pair_start)
in_conflict = (labels_per_group > 1)[group_id]     # rows whose features appear with >1 label

print(f"\nRows analysed: {n:,}")
print(f"Distinct feature vectors: {int(group_id[-1]) + 1:,}")
print(f"Exact duplicate rows (same features and label as an earlier row): {int(is_dup.sum()):,} "
      f"({100 * is_dup.sum() / n:.2f}%)")
print(f"Feature vectors appearing with 2+ different labels: {int((labels_per_group > 1).sum()):,}")
print(f"Rows belonging to those conflicting feature vectors: {int(in_conflict.sum()):,} "
      f"({100 * in_conflict.sum() / n:.2f}%)")
print(f"Largest number of different labels sharing one feature vector: {int(labels_per_group.max())}")

k = len(labels)
report = pd.DataFrame({
    "total_rows": np.bincount(lab, minlength=k),
    "exact_duplicate_rows": np.bincount(lab[is_dup], minlength=k),
    "rows_in_conflicting_vectors": np.bincount(lab[in_conflict], minlength=k),
}, index=labels)
report["pct_duplicate"] = (100 * report["exact_duplicate_rows"] / report["total_rows"]).round(2)
report["pct_in_conflict"] = (100 * report["rows_in_conflicting_vectors"] / report["total_rows"]).round(2)
report = report.sort_values("pct_in_conflict", ascending=False)

print("\nPer label:")
print(report.to_string())

OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
report.rename_axis("Label").to_csv(OUT_FILE, lineterminator="\n")
print(f"\nSaved to {OUT_FILE}")