"""Shared definitions for training: paths, labels, feature sets and the train/validation split."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src" / "preprocessing"))
from apply_preprocessing import load_preprocessor  # noqa: E402
from label_mapping import LABEL_TO_FAMILY  # noqa: E402

LABELS = sorted(LABEL_TO_FAMILY)
CODE = {name: i for i, name in enumerate(LABELS)}
SEED = 42
VAL_FRACTION = 0.05
CAP = 100_000  # max rows per label in the training sample shared by all models
SPLIT_FILE = ROOT / "outputs" / "splits" / "split.npz"
# Experimental third set: also removes columns that grow with the window size
WINDOW_COLUMNS = ["Tot sum", "ack_count", "syn_count", "fin_count", "rst_count"]


def feature_sets():
    """The two sets from the saved preprocessor, plus the experimental no_window set."""
    bundle = load_preprocessor(ROOT / "models" / "preprocessor.joblib")
    sets = dict(bundle["feature_sets_out"])
    sets["no_window"] = [c for c in sets["without_number"] if c not in WINDOW_COLUMNS]
    return sets


def data_files(data_dir, split):
    files = sorted(Path(data_dir, split).glob("*.parquet"))
    if not files:
        raise FileNotFoundError(f"No parquet files in {Path(data_dir, split)}")
    return files


def read_codes(files):
    """Label codes of every row, in file order."""
    parts = []
    for path in files:
        labels = pd.read_parquet(path, columns=["Label"])["Label"]
        parts.append(labels.map(CODE).to_numpy(dtype=np.uint8))
    return np.concatenate(parts)


def make_split(codes, val_fraction=VAL_FRACTION, cap=CAP, seed=SEED):
    """Return boolean masks (is_val, is_fit): stratified validation, then capped training."""
    rng = np.random.default_rng(seed)
    is_val = np.zeros(len(codes), dtype=bool)
    is_fit = np.zeros(len(codes), dtype=bool)
    for c in np.unique(codes):
        idx = rng.permutation(np.flatnonzero(codes == c))
        n_val = int(round(val_fraction * len(idx)))
        is_val[idx[:n_val]] = True
        is_fit[idx[n_val:n_val + cap]] = True
    return is_val, is_fit


def load_rows(files, mask, columns):
    """Read only the rows selected by mask. Returns (X float32, label codes)."""
    n = int(mask.sum())
    X = np.empty((n, len(columns)), dtype=np.float32)  # preallocated: one copy in memory
    y = np.empty(n, dtype=np.int32)
    offset = filled = 0
    for path in files:
        df = pd.read_parquet(path, columns=columns + ["Label"])
        keep = mask[offset:offset + len(df)]
        offset += len(df)
        k = int(keep.sum())
        X[filled:filled + k] = df.loc[keep, columns].to_numpy(dtype=np.float32)
        y[filled:filled + k] = df.loc[keep, "Label"].map(CODE).to_numpy()
        filled += k
    assert offset == len(mask) and filled == n, "data files do not match the split"
    return X, y
