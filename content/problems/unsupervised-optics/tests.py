import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
optics, valleys = mod.optics, mod.valleys


def slow(X, k):
    """The walk with lists, one point after the other."""
    N = len(X)
    d = [[float(np.sqrt(((a - b) ** 2).sum())) for b in X] for a in X]
    core = [sorted(row)[k - 1] for row in d]
    reach, left, order, p = [float("inf")] * N, set(range(1, N)), [0], 0
    while left:
        for q in left:
            reach[q] = min(reach[q], max(core[p], d[p][q]))
        p = min(left, key=lambda q: (reach[q], q))
        left.remove(p)
        order.append(p)
    return order, reach


def test_a_walk_along_a_line():
    order, reach = optics(np.array([[0.0], [1.0], [10.0], [2.0], [11.0]]), 2)
    assert order.tolist() == [0, 1, 3, 2, 4] and reach.tolist() == [np.inf, 1, 8, 1, 1]


def test_the_core_distance_makes_steps_expensive():
    # With three points, the core distance of 0 is 2,
    # although its neighbor is only 1 away.
    order, reach = optics(np.array([[0.0], [1.0], [2.0], [6.0]]), 3)
    assert order.tolist() == [0, 1, 2, 3] and reach.tolist() == [np.inf, 2, 1, 4]


def test_random_points_agree_with_a_slow_walk():
    rng = np.random.default_rng(0)
    for k in (1, 3, 6):
        X = rng.normal(size=(30, 2)) * rng.choice([0.3, 3], size=(30, 1))
        order, reach = optics(X, k)
        want_order, want_reach = slow(X, k)
        assert order.tolist() == want_order and np.allclose(reach, want_reach)


def test_each_point_is_visited_once():
    order, reach = optics(np.zeros((6, 2)), 3)
    assert sorted(order.tolist()) == list(range(6)) and order[0] == 0
    assert reach[0] == np.inf and (reach[1:] == 0).all()


def test_a_cut_gives_groups():
    order, reach = np.array([0, 2, 1, 4, 3]), np.array([np.inf, 5.0, 1.0, 2.0, 9.0])
    # Along the walk: inf, 1, 5, 9, 2.
    assert valleys(order, reach, 4.0).tolist() == [0, 1, 0, 2, 2]
    assert valleys(order, reach, 5.0).tolist() == [0, 0, 0, 1, 1]
    assert valleys(order, reach, 0.5).tolist() == [0, 2, 1, 4, 3]


def test_a_very_high_cut_leaves_one_group():
    order, reach = optics(np.random.default_rng(1).normal(size=(12, 3)), 4)
    assert (
        valleys(order, reach, 1e9).tolist() == [0] * 12
        and valleys(order, reach, np.inf).tolist() == [0] * 12
    )


def test_one_walk_shows_dense_and_loose_groups():
    rng = np.random.default_rng(2)
    group = np.repeat([0, 1, 2], 20)
    X = (
        rng.normal(size=(60, 2)) * np.array([0.1, 0.1, 2])[group][:, None]
        + np.array([[0, 0], [1.5, 0], [30, 0]])[group]
    )
    order, reach = optics(X, 4)
    fine, coarse = (valleys(order, reach, eps) for eps in (0.6, 5.0))
    assert (
        len(set(fine[:20])) == len(set(fine[20:40])) == 1
        and fine[0] != fine[20]
        and len(set(fine[40:])) > 3
    )
    assert len(set(coarse[:40])) == 1 and len(set(coarse[40:])) == 1


def test_impossible_numbers_of_neighbors_are_refused():
    for k in (0, 4):
        with pytest.raises(ValueError):
            optics(np.zeros((3, 1)), k)


def test_it_agrees_with_scikit_learn():
    cluster = pytest.importorskip("sklearn.cluster")
    X = np.random.default_rng(3).normal(size=(40, 2))
    model = cluster.OPTICS(min_samples=5).fit(X)
    order, reach = optics(X, 5)
    assert np.allclose(
        np.sort(reach[1:]), np.sort(model.reachability_[1:])
    ) and np.allclose(reach, model.reachability_)
