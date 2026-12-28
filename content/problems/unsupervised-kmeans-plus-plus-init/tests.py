import numpy as np
import pytest
from _load import load_solution

kmeans_plus_plus_init = load_solution(__file__).kmeans_plus_plus_init

HEAPS = np.array([[0.0], [1.0], [2.0], [100.0], [101.0], [200.0], [202.0]])


def slow(X, k, seed):
    """The four steps, with all distances computed again each time."""
    rng = np.random.default_rng(seed)
    chosen = [rng.integers(len(X))]
    while len(chosen) < k:
        squares = np.array([min(np.sum((x - X[c]) ** 2) for c in chosen) for x in X])
        chosen.append(rng.choice(len(X), p=squares / squares.sum()))
    return X[chosen]


def test_the_result_has_a_row_for_each_center():
    assert kmeans_plus_plus_init(
        np.random.default_rng(0).normal(size=(20, 3)), 4
    ).shape == (4, 3)


def test_a_single_center_is_a_point_drawn_at_random():
    X = np.arange(10.0)[:, None]
    for seed in range(5):
        assert kmeans_plus_plus_init(X, 1, seed)[0, 0] == np.random.default_rng(
            seed
        ).integers(10)


def test_every_heap_gets_a_center():
    for seed in range(20):
        got = kmeans_plus_plus_init(HEAPS, 3, seed)[:, 0]
        assert sorted(round(x / 100) for x in got) == [0, 1, 2], seed


def test_it_follows_the_four_steps():
    rng = np.random.default_rng(1)
    for seed in range(8):
        X = rng.normal(size=(30, 2))
        assert np.allclose(kmeans_plus_plus_init(X, 5, seed), slow(X, 5, seed)), seed


def test_twice_as_far_is_drawn_four_times_as_often():
    # From 0, the points 1 and 2 have the weights 1 and 4.
    X = np.array([[0.0], [1.0], [2.0]])
    second = [kmeans_plus_plus_init(X, 2, seed) for seed in range(3000)]
    after_0 = [c[1, 0] for c in second if c[0, 0] == 0]
    assert abs(np.mean(np.array(after_0) == 2) - 0.8) < 0.05


def test_as_many_centers_as_points_takes_each_once():
    X = np.array([[3.0], [1.0], [4.0], [1.5], [9.0]])
    for seed in range(5):
        assert sorted(kmeans_plus_plus_init(X, 5, seed)[:, 0]) == [
            1.0,
            1.5,
            3.0,
            4.0,
            9.0,
        ]


def test_points_that_are_all_the_same():
    with np.errstate(all="raise"):
        assert np.array_equal(
            kmeans_plus_plus_init(np.full((4, 2), 7.0), 3), np.full((3, 2), 7.0)
        )


def test_a_number_of_centers_that_cannot_be():
    for k in (0, -1, 8):
        with pytest.raises(ValueError):
            kmeans_plus_plus_init(HEAPS, k)


def test_the_points_are_left_as_they_were():
    X = HEAPS.copy()
    kmeans_plus_plus_init(X, 3)[:] = -1
    assert np.array_equal(X, HEAPS)
