import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import sklearn

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "inference"))
from predict import LABEL_TO_FAMILY, MODEL_FILE, Predictor  # noqa: E402

pytestmark = pytest.mark.skipif(not MODEL_FILE.exists(), reason="trained model not present")


@pytest.fixture(scope="module")
def predictor():
    return Predictor()


@pytest.fixture(scope="module")
def sample():
    return pd.read_csv(ROOT / "data" / "sample" / "dashboard_sample_test.csv").head(50)


def test_preprocessor_version(predictor):
    assert sklearn.__version__ == predictor.bundle["sklearn_version"]


def test_feature_order(predictor, sample):
    assert predictor.columns == predictor.bundle["feature_sets_out"]["without_number"]
    shuffled = sample[sample.columns[::-1]]
    pd.testing.assert_frame_equal(predictor.predict(sample), predictor.predict(shuffled))


def test_single_and_batch(predictor, sample):
    batch = predictor.predict(sample)
    single = predictor.predict(sample.iloc[0].to_dict())
    assert len(batch) == len(sample) and len(single) == 1
    assert single.label.iloc[0] == batch.label.iloc[0]


def test_family_and_confidence(predictor, sample):
    r = predictor.predict(sample)
    assert list(r.family) == [LABEL_TO_FAMILY[x] for x in r.label]
    assert r.confidence.between(0, 1).all()
    assert (r.family_confidence >= r.confidence - 1e-6).all()
    assert (r.family_confidence <= 1 + 1e-5).all()


def test_reload_is_reproducible(predictor, sample):
    again = Predictor().predict(sample)
    assert np.allclose(again.confidence, predictor.predict(sample).confidence)


@pytest.mark.parametrize("change", ["missing", "text", "infinite", "empty"])
def test_invalid_input(predictor, sample, change):
    bad = sample.copy()
    if change == "missing":
        bad = bad.drop(columns="Rate")
    elif change == "text":
        bad["Rate"] = "abc"
    elif change == "infinite":
        bad["Rate"] = np.inf
    else:
        bad = bad.head(0)
    with pytest.raises(ValueError):
        predictor.predict(bad)
