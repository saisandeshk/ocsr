import warnings

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
f1, mcc = mod.f1, mod.mcc


import numpy as np
import pytest


def rows(tp, tn, fp, fn):
    return np.repeat([1, 0, 0, 1], [tp, tn, fp, fn]), np.repeat(
        [1, 0, 1, 0], [tp, tn, fp, fn]
    )


def test_four_boxes_by_hand():
    # (6 * 3 - 1 * 2) over the root of 7 * 8 * 4 * 5.
    y, p = rows(6, 3, 1, 2)
    assert mcc(y, p) == pytest.approx(16 / np.sqrt(1120)) and f1(y, p) == pytest.approx(
        12 / 15
    )
    assert type(mcc(y, p)) is type(f1(y, p)) is float


def test_right_and_upside_down():
    y = np.array([1, 0, 0, 1, 0])
    assert (
        mcc(y, y) == pytest.approx(1)
        and mcc(y, 1 - y) == pytest.approx(-1)
        and f1(y, 1 - y) == 0
    )


def test_it_is_the_correlation_of_the_columns():
    rng = np.random.default_rng(0)
    for share in (0.5, 0.1):
        y, p = (rng.random((2, 300)) < share).astype(int)
        p = np.where(rng.random(300) < 0.4, y, p)
        assert mcc(y, p) == pytest.approx(np.corrcoef(y, p)[0, 1])


def test_the_same_answer_for_all_is_worth_nothing():
    y = np.repeat([1, 0], [95, 5])
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        assert (
            mcc(y, np.ones(100, dtype=int)) == 0
            and mcc(y, np.zeros(100, dtype=int)) == 0
        )
        assert mcc(np.ones(100, dtype=int), y) == 0
        assert f1(np.zeros(9, dtype=int), np.zeros(9, dtype=int)) == 0
    assert f1(y, np.ones(100, dtype=int)) > 0.97


def test_the_names_of_the_classes_do_not_matter_for_one_of_them():
    y, p = rows(40, 5, 3, 9)
    assert (
        mcc(1 - y, 1 - p) == pytest.approx(mcc(y, p))
        and abs(f1(1 - y, 1 - p) - f1(y, p)) > 0.3
    )


def test_a_million_rows_do_not_overflow():
    y, p = rows(300_000, 300_000, 200_000, 200_000)
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        assert mcc(y, p) == pytest.approx(0.2)
        assert mcc(y.astype(np.int8), p.astype(np.int8)) == pytest.approx(0.2)


def test_it_agrees_with_scikit_learn():
    metrics = pytest.importorskip("sklearn.metrics")
    y, p = (np.random.default_rng(1).random((2, 150)) < [[0.3], [0.6]]).astype(int)
    assert mcc(y, p) == pytest.approx(metrics.matthews_corrcoef(y, p)) and f1(
        y, p
    ) == pytest.approx(metrics.f1_score(y, p))


def test_the_columns_stay_as_they_are():
    y, p = np.array([1, 0, 1]), np.array([1, 1, 0])
    mcc(y, p)
    f1(y, p)
    assert y.tolist() == [1, 0, 1] and p.tolist() == [1, 1, 0]
