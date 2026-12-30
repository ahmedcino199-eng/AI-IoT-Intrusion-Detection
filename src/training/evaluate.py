"""Phase 4: final evaluation of the frozen models on the TEST set.

    python src/training/evaluate.py --data data/processed --models <phase3 folder> --out <folder>
The models are chosen beforehand (best.json). Do not tune anything after reading these scores.
"""
import argparse
import json
import shutil
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import xgboost as xgb

from common import CODE, data_files
from metrics import evaluate

ap = argparse.ArgumentParser()
ap.add_argument("--data", required=True)
ap.add_argument("--models", required=True)
ap.add_argument("--out", required=True)
args = ap.parse_args()

models, out = Path(args.models), Path(args.out)
out.mkdir(parents=True, exist_ok=True)
config = json.loads((models / "best.json").read_text())["best_config"]
files = data_files(args.data, "test")


def figure(csv, png, size, annotate):
    cm = pd.read_csv(csv, index_col=0)
    share = cm.div(cm.sum(axis=1).clip(lower=1), axis=0)  # each row sums to 1 (recall)
    fig, ax = plt.subplots(figsize=(size, size))
    image = ax.imshow(share, cmap="Blues", vmin=0, vmax=1)
    ax.set_xticks(range(len(cm)), cm.columns, rotation=90)
    ax.set_yticks(range(len(cm)), cm.index)
    ax.set_xlabel("Predicted")
    ax.set_ylabel("True")
    if annotate:
        for (i, j), value in np.ndenumerate(share.to_numpy()):
            ax.text(j, i, f"{value:.2f}", ha="center", va="center",
                    color="white" if value > 0.5 else "black")
    fig.colorbar(image, shrink=0.8)
    fig.tight_layout()
    fig.savefig(png, dpi=200)
    plt.close(fig)


rows = []
for features in ["with_number", "without_number"]:
    info = json.loads((models / f"{features}_{config}.json").read_text())
    target = out / f"test_{features}.json"
    if not target.exists():
        model = xgb.XGBClassifier()
        model.load_model(models / f"{features}_{config}.ubj")
        model.set_params(device="cuda" if shutil.which("nvidia-smi") else "cpu")
        truth, pred = [], []
        for i, path in enumerate(files, 1):
            df = pd.read_parquet(path, columns=info["columns"] + ["Label"])
            pred.append(model.predict(df[info["columns"]].to_numpy("float32")).astype(int))
            truth.append(df["Label"].map(CODE).to_numpy())
            print(f"{features}: file {i}/{len(files)}", flush=True) if i % 10 == 0 else None
        y, p = np.concatenate(truth), np.concatenate(pred)
        result = {"features": features, "config": config, "test_rows": len(y),
                  "test": evaluate(y, p, out, f"test_{features}")}
        target.write_text(json.dumps(result, indent=2))
    test = json.loads(target.read_text())["test"]
    for level in ["34", "8"]:
        rows.append({"features": features, "classes": level,
                     "validation_macro_f1": info["validation"][level]["macro_f1"], **test[level]})
    figure(out / f"test_{features}_confusion_34.csv", out / f"{features}_confusion_34.png", 14, False)
    figure(out / f"test_{features}_confusion_8.csv", out / f"{features}_confusion_8.png", 7, True)

table = pd.DataFrame(rows).round(4)
table.to_csv(out / "test_results.csv", index=False)
print("\nFINAL TEST RESULTS\n" + table.to_string(index=False))
