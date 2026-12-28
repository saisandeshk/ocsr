import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
one_vs_rest, one_vs_one = mod.one_vs_rest, mod.one_vs_one
CORNERS = np.array([[-5.0, 0.0], [0.0, 5.0], [5.0, 0.0], [0.0, -5.0]])


def heaps(centers, seed=0, n=40, spread=1.0):
    rng = np.random.default_rng(seed)
    y = rng.permutation(np.repeat(range(len(centers)), n))
    return np.array(centers, dtype=float)[y] + spread * rng.normal(
        size=(len(y), len(centers[0]))
    ), y


def score(X, t, x):
    A = np.column_stack([X, np.ones(len(X))])
    w = np.linalg.solve(A.T @ A, A.T @ np.where(t, 1.0, -1.0))
    return float(np.append(x, 1.0) @ w)


def test_heaps_in_a_square_are_no_problem():
    X, y = heaps(CORNERS)
    for way in (one_vs_rest, one_vs_one):
        got = way(X, y, CORNERS)
        assert got.shape == (4,) and got.tolist() == [0, 1, 2, 3]


def test_two_classes_give_the_same_both_ways():
    X, y = heaps([[0, 0, 0], [1, 1, 0]], seed=1)
    assert np.array_equal(one_vs_rest(X, y, X), one_vs_one(X, y, X))


def test_the_middle_of_three_is_lost_and_found():
    X, y = heaps([[-6, 0], [0, 0], [6, 0]], seed=2)
    lost, found = one_vs_rest(X, y, X), one_vs_one(X, y, X)
    assert (lost[y == 1] == 1).mean() < 0.3 and (
        lost[y != 1] == y[y != 1]
    ).mean() > 0.95
    assert (found == y).mean() > 0.95


def test_the_largest_score_wins_at_each_new_point():
    X, y = heaps(CORNERS[:3], seed=3, spread=3)
    new = np.random.default_rng(4).normal(size=(15, 2)) * 6
    want = [int(np.argmax([score(X, y == k, x) for k in range(3)])) for x in new]
    assert one_vs_rest(X, y, new).tolist() == want


def test_each_duel_sees_only_its_own_two_classes():
    X, y = heaps(CORNERS, seed=5, spread=4)
    new = np.random.default_rng(6).normal(size=(25, 2)) * 5
    want = []
    for x in new:
        wins = [0] * 4
        for i in range(4):
            for j in range(i + 1, 4):
                both = (y == i) | (y == j)
                wins[j if score(X[both], y[both] == j, x) > 0 else i] += 1
        want.append(wins.index(max(wins)))
    assert one_vs_one(X, y, new).tolist() == want


def test_the_same_number_of_votes_gives_the_smallest_class():
    # Near the center there is a place where each class wins one of the three duels.
    # The answer is 0 there.
    X = np.array(
        [[0.0, 1.0], [0.1, 1.0], [1.0, -1.0], [1.0, -1.1], [-1.0, -1.0], [-1.1, -1.0]]
    )
    y = np.array([0, 0, 1, 1, 2, 2])
    circles = []
    for x in np.stack(
        np.meshgrid(np.linspace(-0.2, 0.2, 41), np.linspace(-0.4, 0.2, 41)), -1
    ).reshape(-1, 2):
        s01, s02, s12 = (
            score(X[y != out], y[y != out] == j, x)
            for out, j in ((2, 1), (1, 2), (0, 2))
        )
        if min(abs(s01), abs(s02), abs(s12)) > 1e-6 and (s01 > 0, s02 > 0, s12 > 0) in (
            (1, 0, 1),
            (0, 1, 0),
        ):
            circles.append(x)
    assert len(circles) > 3 and not one_vs_one(X, y, np.array(circles)).any()


def test_the_data_stay_as_they_are():
    X, y = heaps(CORNERS, seed=7)
    copies = X.copy(), y.copy()
    one_vs_rest(X, y, X)
    one_vs_one(X, y, X)
    assert np.array_equal(X, copies[0]) and np.array_equal(y, copies[1])
