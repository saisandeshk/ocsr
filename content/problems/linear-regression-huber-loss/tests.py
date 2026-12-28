import warnings

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
huber_loss, row_weights, huber_fit = mod.huber_loss, mod.row_weights, mod.huber_fit


import numpy as np
import pytest


def data(seed, n=40):
    rng = np.random.default_rng(seed)
    X = np.column_stack([rng.normal(size=(n, 2)), np.ones(n)])
    return X, X @ [2.0, -1.0, 0.5] + 0.1 * rng.normal(size=n)


def test_a_small_and_a_large_miss():
    # 0.5 * 0.5 ** 2 = 0.125, and 1 * (3 - 0.5) = 2.5.
    got = huber_loss(np.array([0.5, 3.0]), np.zeros(2))
    assert got == pytest.approx(2.625 / 2) and type(got) is float


def test_the_limit_changes_where_the_line_begins():
    assert huber_loss(np.array([3.0]), np.array([0.0]), delta=2.0) == pytest.approx(4.0)
    assert huber_loss(np.array([-3.0]), np.array([0.0]), delta=5.0) == pytest.approx(
        4.5
    )


def test_both_halves_meet_at_the_limit():
    for delta in (0.3, 1.0, 7.0):
        near = [
            huber_loss(np.array([[r]]), np.array([[0.0]]), delta)
            for r in (delta - 1e-7, delta, delta + 1e-7)
        ]
        assert np.allclose(near, delta**2 / 2, atol=1e-5)


def test_the_weights_of_some_misses():
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        got = row_weights(np.array([0.0, 0.5, -2.0, 4.0, -100.0]), 2.0)
    assert np.allclose(got, [1, 1, 1, 0.5, 0.02])


def test_without_rounds_it_is_the_ordinary_line():
    X, y = data(0)
    y[3] = 90.0
    assert np.allclose(huber_fit(X, y, 0.5, steps=0), np.linalg.solve(X.T @ X, X.T @ y))


def test_one_round_solves_the_weighted_problem():
    X, y = data(1)
    y[5] = -60.0
    r = X @ np.linalg.solve(X.T @ X, X.T @ y) - y
    V = np.diag([1.0 if abs(m) <= 0.7 else 0.7 / abs(m) for m in r])
    assert np.allclose(
        huber_fit(X, y, 0.7, steps=1), np.linalg.solve(X.T @ V @ X, X.T @ V @ y)
    )


def test_at_the_end_the_slope_is_zero():
    X, y = data(2)
    y[:4] += [50.0, -80.0, 20.0, 1000.0]
    w = huber_fit(X, y, delta=0.3, steps=200)
    assert np.allclose(X.T @ np.clip(X @ w - y, -0.3, 0.3), 0, atol=1e-6)
    assert np.allclose(w, [2.0, -1.0, 0.5], atol=0.15)


def test_the_loss_never_rises():
    X, y = data(3)
    y[::5] *= -30
    losses = [
        huber_loss(X @ huber_fit(X, y, 0.5, steps), y, 0.5) for steps in range(12)
    ]
    assert (
        all(b <= a + 1e-12 for a, b in zip(losses, losses[1:]))
        and losses[-1] < losses[0] / 1.2
    )


def test_how_far_a_wrong_row_is_off_does_not_matter():
    X, y = data(4)
    fits = []
    for wrong in (1e2, 1e4):
        y[7] = wrong
        fits.append(huber_fit(X, y, 0.3, steps=200))
    assert np.allclose(*fits, atol=1e-6)


def test_the_data_stay_as_they_are():
    X, y = data(5)
    copies = X.copy(), y.copy()
    huber_fit(X, y, 0.1, steps=3)
    assert np.array_equal(X, copies[0]) and np.array_equal(y, copies[1])
