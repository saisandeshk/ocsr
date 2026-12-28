import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
climb, mean_shift = mod.climb, mod.mean_shift


def height(z, X, h):
    return np.exp(-((X - z) ** 2).sum(axis=1) / (2 * h**2)).sum()


def test_one_step_of_two_walkers():
    # Each sees itself with 1 and the other with exp(-2).
    w = np.exp(-2)
    got = climb(np.array([[0.0], [2.0]]), 1.0, 1)
    assert np.allclose(got, [[2 * w / (1 + w)], [2 / (1 + w)]])


def test_no_steps_leave_everybody_at_home():
    X = np.array([[1, 2], [3, 4]])
    got = climb(X, 1.0, 0)
    got += 0.5
    assert got.tolist() == [[1.5, 2.5], [3.5, 4.5]] and X.tolist() == [[1, 2], [3, 4]]


def test_the_data_points_do_not_move_along():
    X = np.random.default_rng(0).normal(size=(12, 2))
    want = X.copy()
    for _ in range(4):
        new = []
        for z in want:
            w = [np.exp(-((x - z) ** 2).sum() / (2 * 0.7**2)) for x in X]
            new.append(sum(a * x for a, x in zip(w, X)) / sum(w))
        want = np.array(new)
    assert np.allclose(climb(X, 0.7, 4), want)


def test_every_step_leads_uphill():
    X = np.random.default_rng(1).normal(size=(30, 3))
    heights = np.array(
        [[height(z, X, 0.8) for z in climb(X, 0.8, s)] for s in range(6)]
    )
    assert (np.diff(heights, axis=0) >= -1e-12).all()


def test_two_heaps_have_two_summits():
    X = np.concatenate([np.linspace(-1, 1, 9), np.linspace(9, 11, 9)])[:, None]
    assert mean_shift(X, 1.0).tolist() == [0] * 9 + [1] * 9
    assert np.allclose(climb(X, 1.0, 300)[[0, -1]], [[0], [10]], atol=1e-3)


def test_the_bandwidth_decides_how_many_groups_there_are():
    X = np.random.default_rng(2).normal(size=(40, 2)) + np.repeat(
        [[0, 0], [7, 0]], 20, axis=0
    )
    counts = [mean_shift(X, h).max() + 1 for h in (0.05, 1.2, 20.0)]
    assert counts[0] > 30 and counts[1:] == [2, 1]


def test_groups_are_numbered_in_the_order_of_their_founders():
    X = np.array([[50.0], [0.0], [50.1], [20.0], [0.1]])
    got = mean_shift(X, 1.0)
    assert got.tolist() == [0, 1, 0, 2, 1] and got.dtype.kind == "i"


def test_walkers_half_a_bandwidth_apart_found_their_own_groups():
    X = np.array([[0.0], [0.9], [0.4], [1.0]])
    assert mean_shift(X, 2.0, steps=0).tolist() == [0, 0, 0, 1]
    # 0.4 is near both founders, 0 and 0.7. The older one gets it.
    assert mean_shift(np.array([[0.0], [0.7], [0.4]]), 1.0, steps=0).tolist() == [
        0,
        1,
        0,
    ]


def test_a_bandwidth_of_zero_is_refused():
    for bandwidth in (0.0, -1.0):
        with pytest.raises(ValueError):
            mean_shift(np.array([[0.0], [1.0]]), bandwidth)
