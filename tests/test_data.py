import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "training"))
from common import LABEL_TO_FAMILY, LABELS, feature_sets, make_split  # noqa: E402

CODES = np.repeat(np.arange(3, dtype=np.uint8), [1000, 200, 40])


def test_split_is_reproducible_and_disjoint():
    a, b = make_split(CODES, cap=100), make_split(CODES, cap=100)
    assert np.array_equal(a[0], b[0]) and np.array_equal(a[1], b[1])
    assert not (a[0] & a[1]).any()


def test_split_is_stratified_and_capped():
    is_val, is_fit = make_split(CODES, cap=100)
    assert np.bincount(CODES[is_val]).tolist() == [50, 10, 2]
    assert np.bincount(CODES[is_fit]).tolist() == [100, 100, 38]


def test_label_mapping():
    assert len(LABELS) == 34
    assert len(set(LABEL_TO_FAMILY.values())) == 8


def test_feature_sets():
    sets = feature_sets()
    assert [len(sets[k]) for k in ("with_number", "without_number", "no_window")] == [40, 39, 34]
    assert "Number" not in sets["without_number"]
