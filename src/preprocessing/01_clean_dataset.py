"""Clean the raw CICIoT2023 files and write the result to data/interim/cleaned/.

Rules (see reports/decisions.md), applied in this order:
  1. Drop rows with a missing Label (cut-off last rows of 9 files).
  2. Drop rows where Rate is +infinity.
  3. Drop rows where IAT is negative.
  4. Fill missing Std and Variance with 0 (rows where Number = 1).
  5. Drop duplicates: rows with the same Label and the same values in the 34 model-input
     columns (features.FEATURE_SETS["without_number"], compared as float32); first kept.
No columns are dropped here. Raw files are never modified.

Pass 1 cleans each file and hashes every row to decide which rows to keep.
Pass 2 re-reads each file, re-applies rules 1-4 and writes only the kept rows.

Run from the project root:  python src/preprocessing/01_clean_dataset.py
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from features import FEATURE_SETS

KEY_COLUMNS = FEATURE_SETS["without_number"]  # duplicates are judged on what a model sees
RAW_DIR = Path("data/raw")
OUT_DIR = Path("data/interim/cleaned")
BY_LABEL_FILE = Path("reports/cleaning_counts_by_label.csv")
SUMMARY_FILE = Path("reports/cleaning_summary.csv")

files = sorted(RAW_DIR.glob("Merged*.csv"))
labels = pd.read_csv("reports/label_counts.csv")["Label"].tolist()
code_of = {name: i for i, name in enumerate(labels)}
k = len(labels)
names = np.array(labels)


def clean_file(path):
    """Apply rules 1-4 to one file; return features, label codes and per-rule counts."""
    df = pd.read_csv(path)
    n_raw = len(df)
    has_label = df["Label"].notna()
    n_no_label = int((~has_label).sum())
    df = df[has_label]

    lab = df["Label"].map(code_of)
    if lab.isna().any():
        raise ValueError(f"{path.name}: a label is not in reports/label_counts.csv")
    lab = lab.to_numpy(dtype=np.uint8)
    feats = df.drop(columns="Label").astype("float64")

    info = {"raw_rows": n_raw, "no_label": n_no_label,
            "raw_by_label": np.bincount(lab, minlength=k)}

    bad = (feats["Rate"] == np.inf).to_numpy()
    info["inf_by_label"] = np.bincount(lab[bad], minlength=k)
    feats, lab = feats[~bad], lab[~bad]

    bad = (feats["IAT"] < 0).to_numpy()
    info["neg_by_label"] = np.bincount(lab[bad], minlength=k)
    feats, lab = feats[~bad], lab[~bad]

    fill = (feats["Std"].isna() | feats["Variance"].isna()).to_numpy()
    info["filled_by_label"] = np.bincount(lab[fill], minlength=k)
    feats = feats.fillna({"Std": 0.0, "Variance": 0.0})

    if not np.isfinite(feats.to_numpy()).all():
        raise ValueError(f"{path.name}: missing or infinite values remain after cleaning")
    return feats.reset_index(drop=True), lab, info


def row_hashes(feats):
    """One 64-bit hash per row, from the model-input columns as float32 (-0.0 becomes 0.0)."""
    key = feats[KEY_COLUMNS].astype("float32") + np.float32(0.0)
    return pd.util.hash_pandas_object(key, index=False).to_numpy()


# ---------- Pass 1: clean, hash, decide which rows to keep ----------
totals = {key: np.zeros(k, dtype=np.int64)
          for key in ("raw_by_label", "inf_by_label", "neg_by_label", "filled_by_label")}
total_raw = no_label = 0
hash_parts, lab_parts = [], []

for path in files:
    feats, lab, info = clean_file(path)
    total_raw += info["raw_rows"]
    no_label += info["no_label"]
    for key in totals:
        totals[key] += info[key]
    hashes = row_hashes(feats)
    assert len(hashes) == len(lab) == len(feats), f"{path.name}: hash and label lengths differ"
    hash_parts.append(hashes)
    lab_parts.append(lab)
    print(f"pass 1: {path.name}")

h = np.concatenate(hash_parts)
lab = np.concatenate(lab_parts)
del hash_parts, lab_parts
n = len(h)
assert len(lab) == n, "total hash and label lengths differ"

pos = np.arange(n, dtype=np.uint32)
order = np.lexsort((pos, lab, h))       # sort by hash, then label, then original position
del pos
hs, ls = h[order], lab[order]
del h

same_hash = hs[1:] == hs[:-1]
same_pair = same_hash & (ls[1:] == ls[:-1])
keep_sorted = np.r_[True, ~same_pair]   # first row of each (key columns, label) is kept
keep = np.empty(n, dtype=bool)
keep[order] = keep_sorted               # back to original row order
del order, same_pair

# Conflicts that remain after de-duplication (same key columns, different labels)
group_id = np.cumsum(np.r_[True, ~same_hash]) - 1
del same_hash
per_vector = np.bincount(group_id[keep_sorted], minlength=int(group_id[-1]) + 1)
in_conflict = (per_vector > 1)[group_id] & keep_sorted
unavoidable = int((per_vector[per_vector > 1] - 1).sum())
conflict_by_label = np.bincount(ls[in_conflict], minlength=k)
conflict_rows = int(in_conflict.sum())
del group_id, hs, ls, keep_sorted, in_conflict

final = int(keep.sum())
cleaned_by_label = np.bincount(lab, minlength=k)
final_by_label = np.bincount(lab[keep], minlength=k)

# ---------- Pass 2: write the kept rows ----------
OUT_DIR.mkdir(parents=True, exist_ok=True)
offset = written = 0
for path in files:
    feats, lab_f, _ = clean_file(path)
    m = len(feats)
    mask = keep[offset:offset + m]
    offset += m
    out = feats[mask].reset_index(drop=True)
    out["Label"] = names[lab_f[mask]]
    out.to_parquet(OUT_DIR / f"{path.stem}.parquet", index=False)
    written += len(out)
    print(f"pass 2: {path.name} -> {len(out):,} rows")

if offset != n or written != final:
    raise RuntimeError("Row counts of pass 1 and pass 2 do not match")

# ---------- Reports ----------
after_1 = total_raw - no_label
after_2 = after_1 - int(totals["inf_by_label"].sum())
after_3 = after_2 - int(totals["neg_by_label"].sum())
steps = [
    ("0 raw rows (all 63 files)", total_raw),
    ("1 drop missing Label", after_1),
    ("2 drop Rate = +inf", after_2),
    ("3 drop negative IAT", after_3),
    ("4 fill missing Std/Variance with 0 (no rows removed)", after_3),
    ("5 drop duplicates (34 model-input columns as float32, same Label)", final),
]
summary = pd.DataFrame(steps, columns=["step", "rows_after"])
summary["rows_removed"] = (-summary["rows_after"].diff()).fillna(0).astype("int64")

by_label = pd.DataFrame({
    "raw_rows": totals["raw_by_label"],
    "dropped_inf_rate": totals["inf_by_label"],
    "dropped_negative_iat": totals["neg_by_label"],
    "filled_std_variance": totals["filled_by_label"],
    "rows_after_rules_1_to_4": cleaned_by_label,
    "dropped_duplicates": cleaned_by_label - final_by_label,
    "final_rows": final_by_label,
    "final_rows_in_conflict": conflict_by_label,
}, index=labels)
by_label["pct_of_final_rows"] = (100 * by_label["final_rows"] / final).round(2)
by_label = by_label.sort_values("final_rows", ascending=False)

BY_LABEL_FILE.parent.mkdir(parents=True, exist_ok=True)
summary.to_csv(SUMMARY_FILE, index=False, lineterminator="\n")
by_label.rename_axis("Label").to_csv(BY_LABEL_FILE, lineterminator="\n")

pd.set_option("display.width", 220)
print("\nCleaning summary")
print(summary.to_string(index=False))
print(f"\nRows with filled Std/Variance that were kept before de-duplication: "
      f"{int(totals['filled_by_label'].sum()):,}")
print(f"\nAfter de-duplication: {final:,} rows, {len(files)} files written to {OUT_DIR}")
print(f"Rows in conflicting feature vectors (same features, different labels): {conflict_rows:,}")
print(f"Unavoidable errors for a model that gives one label per feature vector: "
      f"{unavoidable:,} ({100 * unavoidable / final:.2f}% of final rows)")
print(f"Accuracy ceiling on the de-duplicated data: {100 * (1 - unavoidable / final):.2f}%")
print("\nPer label:")
print(by_label.to_string())
print(f"\nSaved to {SUMMARY_FILE} and {BY_LABEL_FILE}")