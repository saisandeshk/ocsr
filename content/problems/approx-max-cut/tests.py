import itertools

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
spread, cut_by_planes, upper_bound = mod.spread, mod.cut_by_planes, mod.upper_bound


def ring(n):
    return np.roll(np.eye(n), 1, axis=0) + np.roll(np.eye(n), -1, axis=0)


def some_graph(n, share, seed, weights=False):
    rng = np.random.default_rng(seed)
    half = np.triu(rng.random((n, n)) < share, 1) * 1.0
    if weights:
        half *= rng.random((n, n)) * 5
    return half + half.T


def weight(W, side):
    n = len(W)
    return sum(W[i, j] for i in range(n) for j in range(i) if side[i] != side[j])


def best_cut(W):
    n = len(W)
    return max(
        weight(W, (False, *s)) for s in itertools.product([False, True], repeat=n - 1)
    )


def arrow_value(W, V):
    return np.sum(W * (1 - V @ V.T)) / 4


def test_two_neighbors_point_away_from_each_other():
    V = spread(np.array([[0.0, 3.0], [3.0, 0.0]]), 4, 1, np.random.default_rng(0))
    assert V.shape == (2, 4) and np.allclose(V[0], -V[1])
    assert np.allclose(np.linalg.norm(V, axis=1), 1)


def test_the_first_round_step_by_step():
    W = some_graph(5, 0.9, 1, weights=True)
    want = np.random.default_rng(7).normal(size=(5, 3))
    want /= np.linalg.norm(want, axis=1, keepdims=True)
    assert np.allclose(spread(W, 3, 0, np.random.default_rng(7)), want)
    for i in range(5):  # each one sees the new arrows of those before it
        p = sum(W[i, j] * want[j] for j in range(5))
        want[i] = -p / np.sqrt(p @ p)
    assert np.allclose(spread(W, 3, 1, np.random.default_rng(7)), want)


def test_a_lonely_point_keeps_its_arrow():
    W = np.zeros((3, 3))
    W[0, 2] = W[2, 0] = 1.0
    start = spread(W, 3, 0, np.random.default_rng(2))
    V = spread(W, 3, 5, np.random.default_rng(2))
    assert np.allclose(V[1], start[1]) and np.isfinite(V).all()


def test_the_ring_of_five_has_a_known_value():
    V = spread(ring(5), 4, 300, np.random.default_rng(3))
    want = 5 * (1 - np.cos(4 * np.pi / 5)) / 2  # 144 degrees from each to the next
    assert np.isclose(arrow_value(ring(5), V), want)
    assert np.isclose(upper_bound(ring(5), V), want)


def test_planes_make_the_cuts_that_they_should():
    W = some_graph(7, 0.6, 4, weights=True)
    V = np.random.default_rng(5).normal(size=(7, 3))
    value, side = cut_by_planes(W, V, 6, np.random.default_rng(6))
    planes = np.random.default_rng(6).normal(size=(6, 3))
    sides = [[float(v @ r) >= 0 for v in V] for r in planes]
    values = [weight(W, s) for s in sides]
    assert np.isclose(value, max(values)) and type(value) is float
    assert side.dtype == bool and list(side) == sides[int(np.argmax(values))]


def test_a_graph_with_two_sides_is_cut_completely():
    W = np.zeros((9, 9))
    W[:4, 4:] = 1.0
    W += W.T
    rng = np.random.default_rng(8)
    V = spread(W, 6, 200, rng)
    value, side = cut_by_planes(W, V, 5, rng)
    assert value == 20 and len(set(side[:4])) == len(set(side[4:])) == 1
    assert np.isclose(upper_bound(W, V), 20)


def test_the_bound_holds_for_bad_arrows_too():
    for seed in range(6):
        W = some_graph(9, 0.5, seed, weights=True)
        V = spread(W, 5, 0, np.random.default_rng(seed))
        assert upper_bound(W, V) >= best_cut(W) - 1e-9
        assert upper_bound(W, np.ones((9, 2))) >= best_cut(W) - 1e-9


def test_the_bound_by_the_formula():
    W = np.array([[0.0, 2.0, 0.0], [2.0, 0.0, 1.0], [0.0, 1.0, 0.0]])
    V = np.array([[1.0, 0.0], [0.0, 1.0], [1.0, 0.0]])
    # The sums have the lengths 2, 3 and 1.
    small = min(np.roots(np.poly(W + np.diag([2.0, 3.0, 1.0]))).real)
    assert np.isclose(upper_bound(W, V), (6 + 6 - 3 * small) / 4)


def test_the_best_cut_lies_between_the_two_numbers():
    rng = np.random.default_rng(9)
    for seed in range(5):
        W = some_graph(9, 0.6, 20 + seed, weights=True)
        V = spread(W, 6, 200, rng)
        value, _ = cut_by_planes(W, V, 100, rng)
        best, bound = best_cut(W), upper_bound(W, V)
        assert value <= best + 1e-9 and best <= bound + 1e-9
        assert value >= 0.878 * bound


def test_more_rounds_close_the_gap_to_the_bound():
    W = some_graph(40, 0.2, 10)
    gaps = []
    for rounds in (0, 5, 300):
        V = spread(W, 11, rounds, np.random.default_rng(11))
        gaps.append(upper_bound(W, V) - arrow_value(W, V))
    assert gaps[0] > gaps[1] > gaps[2] and gaps[2] < 1e-3


def test_graph_and_arrows_stay_as_they_were():
    W = some_graph(6, 0.5, 12)
    V = spread(W, 3, 3, np.random.default_rng(0))
    copies = W.copy(), V.copy()
    cut_by_planes(W, V, 3, np.random.default_rng(0))
    upper_bound(W, V)
    assert np.array_equal(W, copies[0]) and np.array_equal(V, copies[1])
