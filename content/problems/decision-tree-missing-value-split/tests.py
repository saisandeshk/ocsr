import warnings

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
split_with_gaps, goes_left = mod.split_with_gaps, mod.goes_left


import numpy as np
import pytest

nan = np.nan


def gini(y):
    return (
        1 - sum((np.sum(y == k) / len(y)) ** 2 for k in set(y.tolist()))
        if len(y)
        else 0.0
    )


def test_without_gaps_it_is_an_ordinary_split():
    got = split_with_gaps(np.array([1.0, 2.0, 7.0, 9.0]), np.array([0, 0, 1, 1]))
    assert got == (4.5, True, 0.5) and [type(v) for v in got] == [float, bool, float]


def test_the_gaps_go_where_their_labels_are():
    x = np.array([1.0, 2.0, nan, 7.0, 9.0, nan])
    assert split_with_gaps(x, np.array([0, 0, 1, 1, 1, 1])) == (
        4.5,
        False,
        pytest.approx(4 / 9),
    )
    assert split_with_gaps(x, np.array([0, 0, 0, 1, 1, 0])) == (
        4.5,
        True,
        pytest.approx(4 / 9),
    )


def test_the_gap_itself_is_the_question():
    x = np.array([3.0, nan, 1.0, nan, 2.0])
    assert split_with_gaps(x, np.array([0, 1, 0, 1, 0])) == (
        np.inf,
        False,
        pytest.approx(0.48),
    )


def test_one_known_value_against_the_gaps():
    x = np.array([5.0, nan, 5.0, nan])
    assert split_with_gaps(x, np.array([1, 0, 1, 0])) == (np.inf, False, 0.5)


def test_nothing_to_gain_gives_none():
    assert split_with_gaps(np.array([1.0, nan, 3.0]), np.array([1, 1, 1])) is None
    assert split_with_gaps(np.array([nan, nan]), np.array([0, 1])) is None


def test_among_equal_questions_the_first_is_taken():
    # The gap is one of each label, so both sides give the same.
    x = np.array([1.0, 1.0, 5.0, 5.0, nan, nan])
    assert split_with_gaps(x, np.array([0, 0, 1, 1, 0, 1]))[:2] == (3.0, True)


def test_no_question_is_better():
    rng = np.random.default_rng(0)
    for _ in range(15):
        x = np.where(rng.random(25) < 0.3, nan, rng.integers(0, 8, size=25))
        y = rng.integers(0, 3, size=25)
        most = 0.0
        for t in (*np.arange(-0.5, 8), np.inf):
            for side in (True, False):
                left = np.array([side if v != v else v <= t for v in x])
                most = max(
                    most,
                    gini(y)
                    - left.mean() * gini(y[left])
                    - (~left).mean() * gini(y[~left]),
                )
        assert split_with_gaps(x, y)[2] == pytest.approx(most)


def test_new_values_follow_the_question():
    x = np.array([2.0, nan, 2.1, -np.inf])
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        assert goes_left(x, 2.0, True).tolist() == [True, True, False, True]
        assert goes_left(x, 2.0, False).tolist() == [True, False, False, True]
        assert goes_left(x, np.inf, False).tolist() == [True, False, True, True]


def test_the_column_keeps_its_gaps():
    x = np.array([1.0, nan, 3.0])
    split_with_gaps(x, np.array([0, 1, 1]))
    goes_left(x, 2.0, True)
    assert np.array_equal(x, [1.0, nan, 3.0], equal_nan=True)
