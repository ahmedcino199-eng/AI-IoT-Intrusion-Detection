"""Phase 2: train baselines and XGBoost, scored on VALIDATION only (the test set is not read).

    python src/training/train.py --data data/processed --out /path/to/results
Finished runs are skipped, so the command can simply be run again after a disconnection.
"""
import argparse
import json
import shutil
import time
from pathlib import Path

import joblib
import numpy as np
import xgboost as xgb
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import SGDClassifier
from sklearn.tree import DecisionTreeClassifier

from common import (CAP, LABELS, SEED, VAL_FRACTION, data_files, feature_sets,
                    load_rows, make_split, read_codes)
from metrics import evaluate

ap = argparse.ArgumentParser()
ap.add_argument("--data", required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--cap", type=int, default=CAP)
ap.add_argument("--rounds", type=int, default=400)
args = ap.parse_args()

out = Path(args.out)
out.mkdir(parents=True, exist_ok=True)
device = "cuda" if shutil.which("nvidia-smi") else "cpu"
XGB = dict(n_estimators=args.rounds, max_depth=8, learning_rate=0.15, subsample=0.8,
           colsample_bytree=0.8, tree_method="hist", device=device, random_state=SEED,
           objective="multi:softprob", eval_metric="mlogloss", early_stopping_rounds=20)

# name: (builder, use class weights)
MODELS = {
    "majority": (lambda: DummyClassifier(strategy="most_frequent"), False),
    "linear": (lambda: SGDClassifier(loss="log_loss", max_iter=10, tol=None,
                                     random_state=SEED, n_jobs=-1), True),
    "tree": (lambda: DecisionTreeClassifier(max_depth=20, min_samples_leaf=5,
                                            random_state=SEED), True),
    "forest": (lambda: RandomForestClassifier(n_estimators=50, max_depth=20, min_samples_leaf=5,
                                              max_samples=0.5, random_state=SEED, n_jobs=-1), True),
    "xgb_weighted": (lambda: xgb.XGBClassifier(**XGB), True),
    "xgb_plain": (lambda: xgb.XGBClassifier(**XGB), False),
}

train_files = data_files(args.data, "train")
codes = read_codes(train_files)
is_val, is_fit = make_split(codes, cap=args.cap)
sets = feature_sets()

for features in ["with_number", "without_number"]:
    todo = [m for m in MODELS if not (out / f"{features}_{m}.json").exists()]
    if not todo:
        continue
    columns = sets[features]
    X, y = load_rows(train_files, is_fit, columns)
    Xv, yv = load_rows(train_files, is_val, columns)
    counts = np.bincount(y, minlength=len(LABELS))
    weights = np.sqrt(len(y) / (len(LABELS) * np.maximum(counts, 1)))[y]
    weights /= weights.mean()

    for name in todo:
        build, weighted = MODELS[name]
        model = build()
        sw = weights if weighted else None
        print(f"training {features} / {name} ...", flush=True)
        start = time.time()
        if name.startswith("xgb"):
            model.fit(X, y, sample_weight=sw, eval_set=[(Xv, yv)], verbose=20)
        else:
            model.fit(X, y, sample_weight=sw)
        seconds = time.time() - start
        pred = np.concatenate([model.predict(Xv[i:i + 100_000])
                               for i in range(0, len(Xv), 100_000)]).astype(int)
        result = {"features": features, "model": name, "train_seconds": round(seconds, 1),
                  "train_rows": len(y), "val_rows": len(yv), "cap": args.cap, "seed": SEED,
                  "val_fraction": VAL_FRACTION, "columns": columns, "labels": LABELS,
                  "params": {k: str(v) for k, v in model.get_params().items()},
                  "validation": evaluate(yv, pred, out, f"{features}_{name}")}
        if name.startswith("xgb"):
            result["trees_per_class"] = model.best_iteration + 1
            model.save_model(out / f"{features}_{name}.ubj")
        elif name == "tree":
            joblib.dump(model, out / f"{features}_{name}.joblib", compress=3)
        # written last: its presence marks the run as finished
        (out / f"{features}_{name}.json").write_text(json.dumps(result, indent=2))
        print(f"done {features} / {name}: macro-F1 = {result['validation']['34']['macro_f1']:.4f}"
              f" ({seconds:.0f} s)", flush=True)
        del model
    del X, y, Xv, yv

rows = [json.loads(p.read_text()) for p in sorted(out.glob("*.json"))]
lines = ["features,model,macro_f1_34,accuracy_34,macro_recall_34,macro_f1_8,train_seconds"]
for r in rows:
    v = r["validation"]
    lines.append(f"{r['features']},{r['model']},{v['34']['macro_f1']:.4f},{v['34']['accuracy']:.4f},"
                 f"{v['34']['macro_recall']:.4f},{v['8']['macro_f1']:.4f},{r['train_seconds']}")
(out / "comparison.csv").write_text("\n".join(lines) + "\n")
print("\nVALIDATION RESULTS\n" + "\n".join(lines))
