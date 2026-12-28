import warnings

import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
bumps, shares = mod.bumps, mod.shares


def test_on_a_center_the_bump_is_one():
    centers = np.array([[1.0, 2.0], [4.0, 6.0]])
    got = bumps(centers, centers, 5.0)
    # The two centers are 5 apart: exp(-25 / 50).
    np.testing.assert_allclose(got, [[1, np.exp(-0.5)], [np.exp(-0.5), 1]])


def test_every_bump_against_a_plain_loop():
    rng = np.random.default_rng(0)
    x, centers = rng.normal(size=(6, 3)), rng.normal(size=(4, 3))
    want = [
        [
            np.exp(-sum((a - b) ** 2 for a, b in zip(row, c)) / (2 * 0.7**2))
            for c in centers
        ]
        for row in x
    ]
    np.testing.assert_allclose(bumps(x, centers, 0.7), want)


def test_shares_are_bumps_over_their_sum():
    rng = np.random.default_rng(1)
    x, centers = rng.normal(size=(5, 2)), rng.normal(size=(7, 2))
    b = bumps(x, centers, 0.9)
    np.testing.assert_allclose(
        shares(x, centers, 0.9), b / b.sum(axis=1, keepdims=True)
    )


def test_the_same_distance_gives_the_same_share():
    np.testing.assert_allclose(
        shares(np.array([[0.5]]), np.array([[0.0], [1.0]]), 0.01), [[0.5, 0.5]]
    )


def test_far_from_everything_the_nearest_center_speaks():
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        got = shares(
            np.array([[1000.0], [-1000.0]]), np.array([[0.0], [1.0], [2.0]]), 0.1
        )
    np.testing.assert_allclose(got, [[0, 0, 1], [1, 0, 0]], atol=1e-12)


def test_a_wide_bump_listens_to_all():
    centers = np.array([[0.0], [1.0], [2.0], [3.0]])
    np.testing.assert_allclose(
        shares(np.array([[0.0], [2.2]]), centers, 1e4), np.full((2, 4), 0.25), atol=1e-6
    )


@pytest.mark.parametrize("width", [0.01, 0.3, 1.0, 20.0])
def test_a_value_never_leaves_the_range_of_the_weights(width):
    rng = np.random.default_rng(2)
    x, centers, w = (
        rng.uniform(-9, 9, size=(200, 2)),
        rng.uniform(-3, 3, size=(12, 2)),
        rng.normal(size=12),
    )
    p = shares(x, centers, width)
    np.testing.assert_allclose(p.sum(axis=1), 1)
    values = p @ w
    assert values.min() >= w.min() - 1e-9 and values.max() <= w.max() + 1e-9
