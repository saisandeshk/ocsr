import numpy as np

from _load import load_solution

_module = load_solution(__file__)
dbscan = _module.dbscan


def _by_definition(X, eps, min_points):
    """Core points take the smallest row number that they can see,
    until nothing changes."""
    near = np.array([[np.sqrt(np.sum((a - b) ** 2)) <= eps for b in X] for a in X])
    core = near.sum(axis=1) >= min_points
    root = np.where(core, np.arange(len(X)), len(X))
    for _ in range(len(X)):
        for i in np.flatnonzero(core):
            root[i] = min(root[j] for j in range(len(X)) if near[i, j] and core[j])
    order = {r: n for n, r in enumerate(sorted(set(root[core].tolist())))}
    result = []
    for i in range(len(X)):
        seen = [order[int(root[j])] for j in range(len(X)) if near[i, j] and core[j]]
        result.append(order[int(root[i])] if core[i] else min(seen, default=-1))
    return result


def test_two_groups_and_a_loner():
    X = np.array([[0.0], [1.0], [2.0], [50.0], [10.0], [11.0], [12.0]])
    got = dbscan(X, 1.0, 2)
    assert got.tolist() == [0, 0, 0, -1, 1, 1, 1] and np.issubdtype(
        got.dtype, np.integer
    )


def test_a_chain_is_one_cluster():
    # Neighbors see each other, and the ends are 1999 apart.
    X = np.random.default_rng(0).permutation(np.arange(2000.0))[:, None]
    assert np.all(dbscan(X, 1.0, 2) == 0)


def test_border_points_join_and_do_not_lead_on():
    # -1 0 1 2 3 and 5 6 7 8 9: with 5 points needed within 2,
    # only 1 and 7 are core points. 3 and 5 see each other.
    X = np.array([[-1.0], [0], [1], [2], [3], [5], [6], [7], [8], [9]])
    assert dbscan(X, 2.0, 5).tolist() == [0] * 5 + [1] * 5


def test_a_border_point_between_two_goes_to_the_lower():
    # The point 4 lies within 2 of both 2 and 6, which are the only core points.
    X = np.array([[4.0], [6], [7], [8], [7.5], [2], [1], [0], [0.5]])
    assert dbscan(X, 2.0, 5).tolist() == [0, 0, 0, 0, 0, 1, 1, 1, 1]
    assert dbscan(X[[0, 5, 6, 7, 8, 1, 2, 3, 4]], 2.0, 5).tolist() == [
        0,
        0,
        0,
        0,
        0,
        1,
        1,
        1,
        1,
    ]


def test_numbers_go_by_the_first_core_point():
    # Row 0 is a border point of the group at 10,
    # whose first core point comes after the one at 0.
    X = np.array([[12.0], [0], [1], [-1], [11], [10], [9.5]])
    assert dbscan(X, 1.0, 3).tolist() == [1, 0, 0, 0, 1, 1, 1]


def test_random_points_against_the_definition():
    rng = np.random.default_rng(1)
    for eps, min_points in ((0.35, 3), (0.5, 5), (0.7, 4), (0.45, 1)):
        X = rng.uniform(0, 4, size=(70, 2))
        assert dbscan(X, eps, min_points).tolist() == _by_definition(X, eps, min_points)


def test_only_noise_is_possible():
    assert dbscan(np.arange(4.0)[:, None] * 9, 1.0, 2).tolist() == [-1] * 4


def test_the_points_stay_as_they_were():
    X = np.random.default_rng(2).normal(size=(20, 2))
    before = X.copy()
    dbscan(X, 0.5, 3)
    assert np.array_equal(X, before)
