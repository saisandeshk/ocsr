import warnings

import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
summary, merge, spread = mod.summary, mod.merge, mod.spread
nan = np.nan


def close(a, b):
    return all(np.allclose(x, y, rtol=1e-9) for x, y in zip(a, b, strict=True))


def test_gaps_are_left_out():
    n, m, s = summary(np.array([[1.0, nan], [3.0, 10.0], [nan, nan]]))
    assert n.tolist() == [2, 1] and m.tolist() == [2, 10] and s.tolist() == [2, 0]


def test_two_pieces_by_hand():
    a, b = summary(np.array([[1.0], [3.0]])), summary(np.array([[8.0]]))
    # The mean of 1, 3 and 8 is 4, and the squared distances are 9, 1 and 16.
    n, m, s = merge(a, b)
    assert n.tolist() == [3] and m == pytest.approx([4]) and s == pytest.approx([26])


def test_pieces_of_any_size_give_the_same_as_everything_at_once():
    rng = np.random.default_rng(1)
    X = rng.normal(size=(500, 4)) * [1, 10, 0.1, 5] + [0, 3, -7, 100]
    X[rng.random(X.shape) < [0, 0.3, 0.9, 0.5]] = nan
    for cuts in ([250], [1, 2, 3], [10, 400, 499], list(range(1, 500))):
        total = None
        for piece in np.split(X, cuts):
            total = summary(piece) if total is None else merge(total, summary(piece))
        assert close(total, summary(X))
        assert total[1] == pytest.approx(np.nanmean(X, axis=0)) and spread(
            total
        ) == pytest.approx(np.nanstd(X, axis=0))


def test_the_order_does_not_matter():
    rng = np.random.default_rng(2)
    a, b, c = (summary(rng.normal(size=(n, 2))) for n in (5, 30, 2))
    assert close(merge(merge(a, b), c), merge(a, merge(b, c))) and close(
        merge(a, b), merge(b, a)
    )


def test_columns_without_values():
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        a, b = (
            summary(np.array([[nan, 1.0], [nan, 5.0]])),
            summary(np.array([[nan, nan]])),
        )
        both = merge(a, b)
        assert [x.tolist() for x in both] == [[0, 2], [0, 3], [0, 8]]
        got = spread(both)
    assert np.isnan(got[0]) and got[1] == 2
    assert close(merge(b, a), both)


def test_large_numbers_with_a_small_spread():
    x = np.random.default_rng(3).normal(1e9, 1, (20_000, 1))
    total = summary(x[:5000])
    for i in range(5000, 20_000, 5000):
        total = merge(total, summary(x[i : i + 5000]))
    assert spread(total) == pytest.approx(x.std(axis=0), rel=1e-6)


def test_nothing_that_is_passed_in_changes():
    X = np.array([[1.0, nan], [2.0, 4.0]])
    a, b = summary(X), summary(X[:1])
    before = [x.copy() for x in (*a, *b)]
    merge(a, b)
    spread(a)
    assert all(
        np.array_equal(x, y) for x, y in zip(before, (*a, *b), strict=True)
    ) and np.isnan(X[0, 1])
