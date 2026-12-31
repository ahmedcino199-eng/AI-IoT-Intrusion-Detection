"""List which combinations of labels share identical feature vectors.

Uses the same row hashing as 09_duplicates_and_conflicts.py. Rows with a missing
Label are excluded. Raw files are never modified.

Run from the project root:  python src/data_exploration/10_label_conflict_combinations.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

files = sorted(Path("data/raw").glob("Merged*.csv"))
OUT_FILE = Path("reports/label_conflict_combinations.csv")

labels = pd.read_csv("reports/label_counts.csv")["Label"].tolist()
code_of = {name: i for i, name in enumerate(labels)}

hash_parts, label_parts = [], []
for path in files:
    df = pd.read_csv(path)
    df = df[df["Label"].notna()]
    feats = df.drop(columns="Label").astype("float64") + 0.0
    hash_parts.append(pd.util.hash_pandas_object(feats, index=False).to_numpy())
    label_parts.append(df["Label"].map(code_of).to_numpy(dtype=np.uint8))
    print(f"hashed {path.name}")

h = np.concatenate(hash_parts)
lab = np.concatenate(label_parts)
del hash_parts, label_parts
order = np.lexsort((lab, h))
h, lab = h[order], lab[order]
del order

same_hash = h[1:] == h[:-1]
group_id = np.cumsum(np.r_[True, ~same_hash]) - 1
same_pair = same_hash & (lab[1:] == lab[:-1])
pair_start = np.r_[True, ~same_pair]        # first row of each (vector, label)
labels_per_group = np.bincount(group_id, weights=pair_start).astype(int)
group_rows = np.bincount(group_id)

keep = pair_start & (labels_per_group[group_id] > 1)   # one row per label in a conflicting vector
names = np.array(labels)
pairs = pd.DataFrame({"group": group_id[keep], "label": names[lab[keep]]})

# labels are already in ascending code order within each group (sorted above)
combo = pairs.groupby("group")["label"].agg(" + ".join)
rows = pd.Series(group_rows[combo.index.to_numpy()], index=combo.index)

report = (pd.DataFrame({"labels_sharing_vector": combo, "rows": rows})
          .groupby("labels_sharing_vector")
          .agg(distinct_vectors=("rows", "size"), rows_total=("rows", "sum"))
          .sort_values("rows_total", ascending=False))

print(f"\nConflicting feature vectors: {len(combo):,}")
print(f"Distinct label combinations: {len(report):,}")
print("\nTop 20 combinations by number of rows involved:")
print(report.head(20).to_string())

OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
report.rename_axis("labels_sharing_vector").to_csv(OUT_FILE, lineterminator="\n")
print(f"\nSaved to {OUT_FILE}")