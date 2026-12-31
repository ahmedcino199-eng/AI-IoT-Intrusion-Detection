"""Create the Stage 7 charts from the cleaning counts and the cleaned data.

Label and family charts use the full counts (reports/cleaning_counts_by_label.csv).
Feature charts use a random 2% sample of the cleaned rows (seed 42), read one file at a time.
Raw files are never touched. Charts are saved to outputs/figures/.

Run from the project root:  python src/data_exploration/15_make_charts.py
"""
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "preprocessing"))
from features import FEATURE_SETS
from label_mapping import FAMILIES, LABEL_TO_FAMILY

FIG_DIR = Path("outputs/figures")
FIG_DIR.mkdir(parents=True, exist_ok=True)
FEATURES = FEATURE_SETS["with_number"]
SAMPLE_FRACTION, SEED = 0.02, 42


def save(fig, name):
    fig.tight_layout()
    fig.savefig(FIG_DIR / name, dpi=150)
    plt.close(fig)
    print(f"saved {FIG_DIR / name}")


# ---------- Charts from the full counts ----------
counts = pd.read_csv("reports/cleaning_counts_by_label.csv").set_index("Label")
raw, final = counts["raw_rows"], counts["final_rows"]

# 1. rows per label, before and after cleaning
order = final.sort_values().index
y = np.arange(len(order))
fig, ax = plt.subplots(figsize=(10, 11))
ax.barh(y + 0.2, raw[order], height=0.4, label="Before cleaning")
ax.barh(y - 0.2, final[order], height=0.4, label="After cleaning")
ax.set_yticks(y)
ax.set_yticklabels(order, fontsize=8)
ax.set_xscale("log")
ax.set_xlabel("Rows (log scale)")
ax.set_title("Rows per label, before and after cleaning")
ax.legend(loc="lower right")
save(fig, "fig01_label_distribution.png")

# 2. rows per family
family_final = final.groupby(final.index.map(LABEL_TO_FAMILY)).sum().reindex(FAMILIES)
fig, ax = plt.subplots(figsize=(9, 5))
bars = ax.bar(family_final.index, family_final.values)
for b, v in zip(bars, family_final.values):
    ax.text(b.get_x() + b.get_width() / 2, v, f"{v:,}\n{100 * v / family_final.sum():.2f}%",
            ha="center", va="bottom", fontsize=8)
ax.set_yscale("log")
ax.set_ylim(top=family_final.max() * 6)
ax.set_ylabel("Rows after cleaning (log scale)")
ax.set_title("Rows per attack family (Benign + 7 categories)")
save(fig, "fig02_family_distribution.png")

# 3. class imbalance
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5))
benign = [100 * raw["BENIGN"] / raw.sum(), 100 * final["BENIGN"] / final.sum()]
names = ["Before cleaning", "After cleaning"]
ax1.bar(names, benign, label="Benign")
ax1.bar(names, [100 - b for b in benign], bottom=benign, label="Attack")
for i, b in enumerate(benign):
    ax1.text(i, b + 3, f"Benign {b:.2f}%", ha="center", fontsize=9,
             bbox=dict(facecolor="white", alpha=0.8, edgecolor="none"))
ax1.set_ylabel("Share of rows (%)")
ax1.set_title("Benign vs attack traffic")
ax1.legend(loc="center right")
ranked = final.sort_values(ascending=False)
ax2.bar(range(1, len(ranked) + 1), ranked.values)
ax2.set_yscale("log")
ax2.set_xlabel("Labels ranked by size (1 = largest)")
ax2.set_ylabel("Rows after cleaning (log scale)")
ax2.set_title(f"Class sizes (largest / smallest = {ranked.iloc[0] / ranked.iloc[-1]:,.0f} to 1)")
save(fig, "fig03_class_imbalance.png")

# ---------- Charts from a 2% sample of the cleaned rows ----------
parts = []
for p in sorted(Path("data/interim/cleaned").glob("*.parquet")):
    parts.append(pd.read_parquet(p).sample(frac=SAMPLE_FRACTION, random_state=SEED))
    print(f"sampled {p.name}")
sample = pd.concat(parts, ignore_index=True)
sample["Family"] = sample["Label"].map(LABEL_TO_FAMILY)
sample["Group"] = np.where(sample["Label"] == "BENIGN", "Benign", "Attack")
print(f"\nSample: {len(sample):,} rows; Benign {int((sample['Group'] == 'Benign').sum()):,}")

# 4. feature distributions, Benign vs Attack
panels = [("Rate", True), ("IAT", True), ("Tot sum", True), ("AVG", True),
          ("Header_Length", False), ("Time_To_Live", False), ("Number", False),
          ("syn_flag_number", False)]
fig, axes = plt.subplots(2, 4, figsize=(16, 7))
for ax, (col, use_log) in zip(axes.ravel(), panels):
    data = {g: sample.loc[sample["Group"] == g, col] for g in ("Benign", "Attack")}
    if use_log:
        data = {g: np.log10(v[v > 0]) for g, v in data.items()}
    lo = min(v.min() for v in data.values())
    hi = max(v.max() for v in data.values())
    bins = np.linspace(lo, hi, 50)
    for g, v in data.items():
        ax.hist(v, bins=bins, density=True, histtype="step", linewidth=1.5, label=g)
    ax.set_title(f"log10({col})" if use_log else col, fontsize=10)
    ax.set_yticks([])
axes[0, 0].legend(fontsize=8)
fig.suptitle("Feature distributions, Benign vs Attack (2% sample, density)")
save(fig, "fig04_feature_distributions.png")

# 5. correlation heatmap
corr = sample[FEATURES].corr().fillna(0.0)  # constant columns in the sample give NaN -> 0
fig, ax = plt.subplots(figsize=(12, 10))
im = ax.imshow(corr.values, cmap="coolwarm", vmin=-1, vmax=1)
ax.set_xticks(range(len(FEATURES)))
ax.set_xticklabels(FEATURES, rotation=90, fontsize=7)
ax.set_yticks(range(len(FEATURES)))
ax.set_yticklabels(FEATURES, fontsize=7)
fig.colorbar(im, ax=ax, shrink=0.8)
ax.set_title("Correlation (Pearson) between the 35 model-input features, 2% sample")
save(fig, "fig05_correlation_heatmap.png")
iu = np.triu_indices(len(FEATURES), k=1)
pairs = pd.DataFrame({"feature_a": np.array(FEATURES)[iu[0]],
                      "feature_b": np.array(FEATURES)[iu[1]],
                      "correlation": corr.values[iu]})
top = pairs.reindex(pairs["correlation"].abs().sort_values(ascending=False).index).head(20)
top.to_csv("reports/top_correlations.csv", index=False, lineterminator="\n")

# 6. window size by family
share100 = ((sample["Number"] == 100).groupby(sample["Family"]).mean().reindex(FAMILIES) * 100)
fig, ax = plt.subplots(figsize=(9, 5))
bars = ax.bar(share100.index, share100.values)
for b, v in zip(bars, share100.values):
    ax.text(b.get_x() + b.get_width() / 2, v + 1, f"{v:.1f}%", ha="center", fontsize=9)
ax.set_ylim(0, 115)
ax.set_ylabel("Rows with Number = 100 (%)")
ax.set_title("Window size by family: Number = 100 vs Number = 10")
save(fig, "fig06_number_by_family.png")

# 7. average feature profile per family (each column scaled 0-1 across families)
cols = [c for c in FEATURES if c != "Protocol Type"]
means = sample.groupby("Family")[cols].mean().reindex(FAMILIES)
means.rename_axis("Family").to_csv("reports/family_feature_means.csv", lineterminator="\n")
span = (means.max() - means.min()).replace(0, np.nan)
norm = ((means - means.min()) / span).fillna(0.0)
fig, ax = plt.subplots(figsize=(13, 5))
im = ax.imshow(norm.values, aspect="auto", cmap="viridis")
ax.set_xticks(range(len(cols)))
ax.set_xticklabels(cols, rotation=90, fontsize=7)
ax.set_yticks(range(len(FAMILIES)))
ax.set_yticklabels(FAMILIES)
fig.colorbar(im, ax=ax, shrink=0.8, label="relative mean (0 = lowest family, 1 = highest)")
ax.set_title("Average feature value per family (each feature scaled 0-1 across families)")
save(fig, "fig07_family_profile.png")

# ---------- Numbers behind the charts ----------
pd.set_option("display.width", 200)
print("\nTop 20 correlated feature pairs (Pearson, sample):")
print(top.round(3).to_string(index=False))
print("\nMedians, Benign vs Attack (sample):")
print(sample.groupby("Group")[[c for c, _ in panels]].median().T.round(4).to_string())
print("\nRows with Number = 100 by family (%):")
print(share100.round(1).to_string())