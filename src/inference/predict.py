"""Predict the attack label, family and confidence for traffic windows.

    from predict import Predictor            # with src/inference on sys.path
    predictor = Predictor()
    predictor.predict(df)                    # DataFrame, one dict, or a list of dicts

    python src/inference/predict.py input.csv --out predictions.csv

Input columns: those in models/input_schema.json (original, unscaled values).
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src" / "preprocessing"))
from apply_preprocessing import load_preprocessor, transform  # noqa: E402
from label_mapping import LABEL_TO_FAMILY  # noqa: E402

MODEL_FILE = ROOT / "models" / "xgb_without_number.ubj"


class Predictor:
    def __init__(self, model_file=MODEL_FILE, preprocessor=ROOT / "models" / "preprocessor.joblib"):
        model_file = Path(model_file)
        info_file = model_file.with_suffix(".json")
        for path in (model_file, info_file):
            if not path.exists():
                raise FileNotFoundError(f"{path} is missing. Get the model files from Drive.")
        info = json.loads(info_file.read_text())
        self.columns, self.labels = info["columns"], info["labels"]
        self.families = np.array([LABEL_TO_FAMILY[name] for name in self.labels])
        self.bundle = load_preprocessor(preprocessor)
        if self.columns != self.bundle["feature_sets_out"][info["features"]]:
            raise ValueError("Model and preprocessor do not agree on the feature order")
        self.feature_set = info["features"]
        self.model = xgb.XGBClassifier()
        self.model.load_model(model_file)
        self.model.set_params(device="cpu")

    def predict(self, data):
        if isinstance(data, dict):
            data = [data]
        df = data if isinstance(data, pd.DataFrame) else pd.DataFrame(data)
        if df.empty:
            raise ValueError("No rows to predict")
        needed = self.bundle["numeric_columns"] + self.bundle["categorical_columns"]
        missing = [c for c in needed if c not in df.columns]
        if missing:
            raise ValueError(f"Missing input columns: {missing}")
        try:
            df = df[needed].apply(pd.to_numeric)
        except (ValueError, TypeError) as error:
            raise ValueError(f"Non-numeric value in the input: {error}") from error

        X = transform(df, self.bundle, self.feature_set)  # rejects missing/infinite values
        proba = self.model.predict_proba(X[self.columns].to_numpy("float32"))
        best = proba.argmax(axis=1)
        family = self.families[best]
        seen = self.bundle["encoder"].categories_[0]
        return pd.DataFrame({
            "label": np.array(self.labels)[best],
            "family": family,
            "confidence": proba[np.arange(len(best)), best],
            # probability of the whole family: sum over its labels
            "family_confidence": [float(p[self.families == f].sum()) for p, f in zip(proba, family)],
            "unknown_protocol": ~df[self.bundle["categorical_columns"][0]].isin(seen).to_numpy(),
        }, index=df.index)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("input")
    ap.add_argument("--out", default="predictions.csv")
    args = ap.parse_args()
    result = Predictor().predict(pd.read_csv(args.input))
    result.to_csv(args.out, index=False)
    print(result.head(10).to_string())
