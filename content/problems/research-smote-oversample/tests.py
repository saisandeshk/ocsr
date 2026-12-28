import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
neighbors, smote = mod.neighbors, mod.smote


def test_the_closest_others_in_order():
    X = np.array([[0.0], [1.0], [3.0], [7.0]])
    assert neighbors(X, 2).tolist() == [[1, 2], [0, 2], [1, 0], [2, 1]]


def test_nobody_is_their_own_neighbor():
    X = np.array([[5.0, 5.0], [5.0, 5.0], [9.0, 9.0]])
    assert neighbors(X, 1).tolist() == [[1], [0], [0]]


def test_equally_close_ones_take_the_smaller_number():
    X = np.array([[0.0], [2.0], [-2.0], [2.0]])
    assert neighbors(X, 3)[0].tolist() == [1, 2, 3]


def test_all_directions_count_for_the_distance():
    X = np.array([[0.0, 0.0], [3.0, 3.0], [0.0, 4.0]])
    assert neighbors(X, 1).tolist() == [[2], [2], [1]]


def test_new_points_lie_between_two_neighbors():
    X = np.random.default_rng(1).normal(size=(30, 3))
    near = neighbors(X, 4)
    for p in smote(X, 60, 4, np.random.default_rng(2)):
        gaps = [
            np.linalg.norm(p - X[i])
            + np.linalg.norm(p - X[j])
            - np.linalg.norm(X[i] - X[j])
            for i in range(30)
            for j in near[i]
        ]
        assert min(gaps) == pytest.approx(0, abs=1e-9)


def test_the_draws_are_used_as_they_were_described():
    X = np.array([[0.0, 0.0], [10.0, 0.0], [0.0, 40.0]])
    new = smote(X, 50, 2, np.random.default_rng(3))
    rng = np.random.default_rng(3)
    i, j, u = rng.integers(3, size=50), rng.integers(2, size=50), rng.random(50)
    partner = np.array([[1, 2], [0, 2], [0, 1]])[i, j]
    assert new == pytest.approx(
        np.array([X[a] + t * (X[b] - X[a]) for a, b, t in zip(i, partner, u)])
    )


def test_with_one_neighbor_far_points_stay_apart():
    X = np.array([[0.0], [1.0], [100.0], [101.0]])
    new = smote(X, 200, 1, np.random.default_rng(4))
    assert (
        new.shape == (200, 1)
        and not ((new > 1.0001) & (new < 99.9999)).any()
        and (new > 50).any()
        and (new < 50).any()
    )


def test_the_points_that_are_passed_in_stay():
    X = np.random.default_rng(5).normal(size=(8, 2))
    before = X.copy()
    smote(X, 5, 3, np.random.default_rng(6))
    assert np.array_equal(X, before) and smote(
        X, 0, 3, np.random.default_rng(7)
    ).shape == (0, 2)
