import warnings

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
contrastive_loss, contrastive_gradient = mod.contrastive_loss, mod.contrastive_gradient


import numpy as np
import pytest


def random_pairs(seed, N=8, P=25, K=3):
    rng = np.random.default_rng(seed)
    i = rng.integers(0, N, size=P)
    pairs = np.column_stack([i, (i + rng.integers(1, N, size=P)) % N])
    return rng.normal(size=(N, K)) * 0.6, pairs, rng.random(P) < 0.4


def test_four_pairs_by_hand():
    Z = np.array([[0.0, 0.0], [3.0, 4.0], [0.0, 0.5]])
    pairs = np.array([[0, 1], [0, 1], [0, 2], [2, 0]])
    # Same: 25 and 0.25. Different: 5 is beyond the margin of 2,
    # and 0.5 is 1.5 short of it.
    got = contrastive_loss(Z, pairs, np.array([True, False, True, False]), margin=2.0)
    assert got == pytest.approx((25 + 0 + 0.25 + 2.25) / 4) and type(got) is float


def test_the_loss_agrees_with_a_loop():
    Z, pairs, same = random_pairs(0)
    want = 0.0
    for (i, j), s in zip(pairs, same):
        d = np.sqrt(sum((Z[i] - Z[j]) ** 2))
        want += d**2 if s else max(0, 1.3 - d) ** 2
    assert contrastive_loss(Z, pairs, same, 1.3) == pytest.approx(want / 25)


def test_the_gradient_is_the_slope_of_the_loss():
    Z, pairs, same = random_pairs(1)
    got = contrastive_gradient(Z, pairs, same, 1.3)
    assert got.shape == Z.shape
    for n in range(8):
        for k in range(3):
            up, down = Z.copy(), Z.copy()
            up[n, k] += 1e-6
            down[n, k] -= 1e-6
            slope = (
                contrastive_loss(up, pairs, same, 1.3)
                - contrastive_loss(down, pairs, same, 1.3)
            ) / 2e-6
            assert got[n, k] == pytest.approx(slope, abs=1e-6)


def test_a_row_in_many_pairs_is_pulled_by_all():
    Z = np.array([[0.0], [1.0], [1.0], [1.0]])
    pairs, same = np.array([[0, 1], [0, 2], [3, 0]]), np.ones(3, dtype=bool)
    assert np.allclose(
        contrastive_gradient(Z, pairs, same), [[-2], [2 / 3], [2 / 3], [2 / 3]]
    )


def test_beyond_the_margin_nothing_happens():
    Z = np.array([[0.0, 0.0], [5.0, 0.0], [1.0, 0.0]])
    pairs, same = np.array([[0, 1], [0, 2]]), np.zeros(2, dtype=bool)
    assert (
        contrastive_loss(Z, pairs, same) == 0
        and not contrastive_gradient(Z, pairs, same).any()
    )


def test_two_strangers_in_one_place_give_no_nan():
    Z = np.zeros((2, 3))
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        assert (
            contrastive_gradient(Z, np.array([[0, 1]]), np.array([False]), 2.0).tolist()
            == [[0, 0, 0]] * 2
        )
        assert contrastive_loss(Z, np.array([[0, 1]]), np.array([False]), 2.0) == 4


def test_only_friends_make_everything_collapse():
    Z, pairs, same = random_pairs(2, P=60)
    for strangers in (True, False):
        Y = Z.copy()
        use = same | strangers
        for _ in range(500):
            Y -= 0.5 * contrastive_gradient(Y, pairs[use], same[use])
        spread = np.linalg.norm(Y - Y.mean(axis=0), axis=1).max()
        assert (
            spread > 0.3
            if strangers
            else np.linalg.norm(
                Y[pairs[same][:, 0]] - Y[pairs[same][:, 1]], axis=1
            ).max()
            < 1e-6
        )


def test_what_is_passed_in_stays():
    Z, pairs, same = random_pairs(3)
    copies = Z.copy(), pairs.copy(), same.copy()
    contrastive_loss(Z, pairs, same)
    contrastive_gradient(Z, pairs, same)
    assert all(np.array_equal(a, b) for a, b in zip((Z, pairs, same), copies))
