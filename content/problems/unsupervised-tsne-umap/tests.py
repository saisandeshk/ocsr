import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
affinities, gradient = mod.affinities, mod.gradient


def perplexities(P):
    return np.array([2 ** -sum(p * np.log2(p) for p in row if p > 0) for row in P])


def loss(P, Y):
    N = len(Y)
    w = {
        (i, j): 1 / (1 + ((Y[i] - Y[j]) ** 2).sum())
        for i in range(N)
        for j in range(N)
        if i != j
    }
    total = sum(w.values())
    return sum(P[i, j] * np.log(P[i, j] / (w[i, j] / total)) for i, j in w)


def test_each_row_is_a_distribution_over_the_others():
    X = np.random.default_rng(0).normal(size=(25, 4))
    P = affinities(X, 5)
    assert (
        P.shape == (25, 25)
        and np.allclose(P.sum(axis=1), 1)
        and (np.diag(P) == 0).all()
        and (P >= 0).all()
    )


def test_every_point_has_the_same_perplexity():
    rng = np.random.default_rng(1)
    X = rng.normal(size=(40, 3)) * np.where(np.arange(40) < 20, 1, 100)[:, None]
    for target in (1.5, 7, 30, 38):
        assert np.allclose(perplexities(affinities(X, target)), target, rtol=2e-4)


def test_the_logarithm_falls_evenly_with_the_squared_distance():
    X = np.array([[0.0], [1.0], [3.0], [4.5], [-2.0]])
    p = affinities(X, 3)[0]
    slopes = [np.log(p[1] / p[j]) / (X[j, 0] ** 2 - 1) for j in (2, 3, 4)]
    assert np.allclose(slopes, slopes[0]) and slopes[0] > 0


def test_three_points_can_be_solved_by_hand():
    # Two neighbors at the same distance have a half each,
    # so the perplexity is 2 for every beta. The ends lean.
    P = affinities(np.array([[0.0], [1.0], [2.0]]), 1.9)
    assert (
        np.allclose(P[1], [0.5, 0, 0.5])
        and P[0, 1] > 0.5 > P[0, 2]
        and np.allclose(P[0], P[2][::-1])
    )


def test_the_units_do_not_matter():
    X = np.random.default_rng(2).normal(size=(20, 3))
    P = affinities(X, 6)
    for unit in (1e-9, 1e9):
        assert np.allclose(affinities(unit * X, 6), P, atol=1e-6)


def test_the_gradient_is_the_slope_of_the_loss():
    rng = np.random.default_rng(3)
    P = rng.random((7, 7))
    np.fill_diagonal(P, 0)
    P = (P + P.T) / (P + P.T).sum()
    Y = rng.normal(size=(7, 2))
    got = gradient(P, Y)
    assert got.shape == (7, 2)
    for i, k in ((0, 0), (3, 1), (6, 0)):
        up, down = Y.copy(), Y.copy()
        up[i, k] += 1e-5
        down[i, k] -= 1e-5
        assert got[i, k] == pytest.approx(
            (loss(P, up) - loss(P, down)) / 2e-5, rel=1e-4
        )


def test_neighbors_attract_and_strangers_repel():
    P = np.array([[0.0, 0.5, 0.0], [0.5, 0.0, 0.0], [0.0, 0.0, 0.0]])
    Y = np.array([[0.0, 0.0], [2.0, 0.0], [0.0, 1.0]])
    step = -gradient(P, Y)
    assert (
        step[0, 0] > 0
        and step[1, 0] < 0
        and step[2, 1] > 0
        and np.allclose(step.sum(axis=0), 0)
    )


def test_the_width_of_a_group_is_lost_before_the_drawing():
    X = np.random.default_rng(4).normal(size=(30, 5))
    far = np.vstack([X, 50 * X + 1e5])
    P = affinities(far, 8)
    assert (
        np.allclose(P[:30, :30], P[30:, 30:], atol=1e-6) and P[:30, 30:].max() < 1e-12
    )


def test_what_is_passed_in_stays():
    rng = np.random.default_rng(5)
    X, Y = rng.normal(size=(9, 2)), rng.normal(size=(9, 2))
    copies = X.copy(), Y.copy()
    P = affinities(X, 3)
    again = P.copy()
    gradient(P, Y)
    assert (
        np.array_equal(X, copies[0])
        and np.array_equal(Y, copies[1])
        and np.array_equal(P, again)
    )
