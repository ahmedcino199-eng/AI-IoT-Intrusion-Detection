"""Apply the fitted preprocessing (scaling + one-hot encoding) to cleaned rows.

The same function is used by the training pipeline, by Student 2's notebooks and by the
dashboard, so everyone transforms data in exactly the same way.

    import sys; sys.path.append("src/preprocessing")
    from apply_preprocessing import load_preprocessor, transform
    bundle = load_preprocessor("models/preprocessor.joblib")
    X = transform(df, bundle)                      # scaled numeric columns + one-hot Protocol Type
    X = transform(df, bundle, "without_number")    # the same, without the Number column

`df` must contain the input columns listed in bundle["numeric_columns"] and
bundle["categorical_columns"] (extra columns such as Label are ignored) and must already
follow the cleaning rules: no missing or infinite values.
"""
import joblib
import numpy as np
import pandas as pd


def load_preprocessor(path="models/preprocessor.joblib"):
    """Load the saved bundle. Needs the scikit-learn version recorded in bundle['sklearn_version']."""
    return joblib.load(path)


def transform(df, bundle, feature_set="with_number"):
    """Return the model-input columns (float32) for the rows of df."""
    if feature_set not in bundle["feature_sets_out"]:
        raise ValueError(f"feature_set must be one of {list(bundle['feature_sets_out'])}")
    needed = bundle["numeric_columns"] + bundle["categorical_columns"]
    missing = [c for c in needed if c not in df.columns]
    if missing:
        raise ValueError(f"Missing input columns: {missing}")

    numeric = df[bundle["numeric_columns"]].to_numpy(dtype="float64")
    categorical = df[bundle["categorical_columns"]].to_numpy(dtype="float64")
    if not (np.isfinite(numeric).all() and np.isfinite(categorical).all()):
        raise ValueError("Input has missing or infinite values; apply the cleaning rules first")

    scaled = bundle["scaler"].transform(numeric)
    onehot = bundle["encoder"].transform(categorical)
    out = pd.DataFrame(np.hstack([scaled, onehot]).astype("float32"),
                       columns=bundle["output_columns"], index=df.index)
    return out[bundle["feature_sets_out"][feature_set]]