"""Phase 3: tune XGBoost on VALIDATION only, then repeat the best setup without Number.

    python src/training/tune.py --data data/processed --out /path/to/results
Finished runs are skipped. The test set is not read.
"""
import argparse
import json
import shutil
import time
from pathlib import Path

import numpy as np
import xgboost as xgb

from common import (LABELS, SEED, data_files, feature_sets, load_rows, make_split,
                    read_codes)
from metrics import evaluate

# name: (rows per class, max_depth, max boosting rounds)
CONFIGS = {
    "more_trees": (100_000, 8, 1000),
    "deeper": (100_000, 10, 800),
    "more_data": (300_000, 8, 1000),
    "more_data_deeper": (300_000, 10, 800),
}

ap = argparse.ArgumentParser()
ap.add_argument("--data", required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--shrink", type=int, default=1, help="divide rows and rounds (quick code test)")
args = ap.parse_args()

out = Path(args.out)
out.mkdir(parents=True, exist_ok=True)
device = "cuda" if shutil.which("nvidia-smi") else "cpu"
train_files = data_files(args.data, "train")
codes = read_codes(train_files)
sets = feature_sets()


def run(name, features):
    target = out / f"{features}_{name}.json"
    if not target.exists():
        cap, depth, rounds = CONFIGS[name]
        cap, rounds = cap // args.shrink, max(2, rounds // args.shrink)
        columns = sets[features]
        is_val, is_fit = make_split(codes, cap=cap)  # validation rows do not depend on cap
        X, y = load_rows(train_files, is_fit, columns)
        Xv, yv = load_rows(train_files, is_val, columns)
        params = dict(n_estimators=rounds, max_depth=depth, learning_rate=0.15, subsample=0.8,
                      colsample_bytree=0.8, tree_method="hist", device=device,
                      random_state=SEED, objective="multi:softprob", eval_metric="mlogloss",
                      early_stopping_rounds=30)
        print(f"training {features} / {name} on {len(y):,} rows ...", flush=True)
        model = xgb.XGBClassifier(**params)
        start = time.time()
        model.fit(X, y, eval_set=[(Xv, yv)], verbose=50)
        seconds = time.time() - start
        pred = np.concatenate([model.predict(Xv[i:i + 100_000])
                               for i in range(0, len(Xv), 100_000)]).astype(int)
        model_file = out / f"{features}_{name}.ubj"
        model.save_model(model_file)
        result = {"features": features, "model": name, "cap": cap, "seed": SEED,
                  "params": params, "columns": columns, "labels": LABELS,
                  "train_rows": len(y), "val_rows": len(yv),
                  "train_seconds": round(seconds, 1),
                  "trees_per_class": model.best_iteration + 1,
                  "model_mb": round(model_file.stat().st_size / 1e6, 1),
                  "validation": evaluate(yv, pred, out, f"{features}_{name}")}
        target.write_text(json.dumps(result, indent=2))
    r = json.loads(target.read_text())
    v = r["validation"]["34"]
    print(f"{features} / {name}: macro-F1 {v['macro_f1']:.4f}, accuracy {v['accuracy']:.4f}, "
          f"trees {r['trees_per_class']}, model {r['model_mb']} MB", flush=True)
    return v["macro_f1"]


scores = {name: run(name, "with_number") for name in CONFIGS}
best = max(scores, key=scores.get)
other = run(best, "without_number")
summary = {"best_config": best, "with_number_macro_f1": scores[best],
           "without_number_macro_f1": other}
(out / "best.json").write_text(json.dumps(summary, indent=2))
print("\nBEST:", summary)
