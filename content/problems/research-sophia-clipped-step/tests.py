import itertools

import numpy as np

from _load import load_solution

_module = load_solution(__file__)
curvatures, sophia_step = _module.curvatures, _module.sophia_step


class _Coins:
    """Gives the vectors that it was made with, one for each call."""

    def __init__(self, vectors):
        self.vectors = [np.array(v, dtype=float) for v in vectors]

    def choice(self, values, size):
        assert sorted(values) == [-1, 1]
        return self.vectors.pop(0).reshape(size)


def test_a_step_with_and_without_the_clip():
    # Quotients 1 / (2 * 1) = 0.5, 6 / (2 * 1) = 3 and -6 / (2 * 1) = -3.
    got = sophia_step(
        np.array([1.0, 1.0, 1.0]),
        np.array([1.0, 6.0, -6.0]),
        np.ones(3),
        lr=0.1,
        gamma=2.0,
    )
    assert np.allclose(got, [0.95, 0.9, 1.1])


def test_negative_or_no_curvature_still_goes_downhill():
    got = sophia_step(
        np.zeros(4),
        np.array([0.3, -0.3, 0.3, 0.0]),
        np.array([-5.0, -5.0, 0.0, 0.0]),
        lr=0.01,
        gamma=1.0,
    )
    assert np.allclose(got, [-0.01, 0.01, -0.01, 0])


def test_the_bound_counts_after_the_factor():
    # gamma * h = 0.5 is above the bound of 0.4,
    # although h alone would be 50 and 0.004 / gamma is far below it.
    got = sophia_step(
        np.zeros(2),
        np.array([0.1, 0.1]),
        np.array([50.0, 0.004]),
        lr=1.0,
        gamma=0.01,
        eps=0.4,
    )
    assert np.allclose(got, [-0.2, -0.25])


def test_equal_rate_and_gamma_are_the_step_of_newton():
    # The parabola with its minimum at 3 and the curvature 40.
    w = np.array([3.02])
    assert np.allclose(
        sophia_step(w, 40 * (w - 3), np.array([40.0]), lr=0.1, gamma=0.1), 3
    )


def test_the_estimate_for_given_coins():
    H = np.array([[2.0, 1.0, 0.0], [1.0, -3.0, 4.0], [0.0, 4.0, 5.0]])
    one = curvatures(lambda u: H @ u, 3, _Coins([[1, -1, 1]]), draws=1)
    assert np.allclose(one, [1, -8, 1])
    two = curvatures(lambda u: H @ u, 3, _Coins([[1, -1, 1], [1, 1, 1]]), draws=2)
    assert np.allclose(two, [2, -3, 5])


def test_all_possible_coins_together_are_exact():
    H = np.random.default_rng(0).normal(size=(4, 4))
    H = H + H.T
    coins = list(itertools.product([-1, 1], repeat=4))
    assert np.allclose(
        curvatures(lambda u: H @ u, 4, _Coins(coins), draws=16), np.diag(H)
    )


def test_a_diagonal_matrix_needs_a_single_draw():
    d = np.array([1.0, -2.0, 30.0, 0.0, 5.0])
    assert np.allclose(
        curvatures(lambda u: d * u, 5, np.random.default_rng(1), draws=1), d
    )


def test_each_draw_has_new_coins_and_one_product():
    seen, H = [], np.ones((6, 6))
    got = curvatures(
        lambda u: seen.append(tuple(u)) or H @ u, 6, np.random.default_rng(2), draws=40
    )
    assert len(seen) == 40 and len(set(seen)) > 20
    rng = np.random.default_rng(2)
    want = np.mean(
        [u * (H @ u) for u in (rng.choice([-1.0, 1.0], size=6) for _ in range(40))],
        axis=0,
    )
    assert np.allclose(got, want)


def test_what_is_passed_in_stays():
    w, m, h = np.ones(3), np.full(3, 2.0), np.full(3, -1.0)
    sophia_step(w, m, h, 0.1, 0.1)
    assert (w == 1).all() and (m == 2).all() and (h == -1).all()
