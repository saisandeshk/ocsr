from collections import Counter

import numpy as np

from _load import load_solution

_module = load_solution(__file__)
knn_classify = _module.knn_classify


def _by_hand(X, labels, q, k):
    """The definition, one query at a time."""
    order = sorted(
        range(len(X)), key=lambda i: (sum((a - b) ** 2 for a, b in zip(X[i], q)), i)
    )[:k]
    votes = Counter(int(labels[i]) for i in order)
    most = max(votes.values())
    return next(int(labels[i]) for i in order if votes[int(labels[i])] == most)


def test_one_neighbor_gives_its_own_class():
    X = np.array([[0.0, 0], [4, 0], [0, 3]])
    got = knn_classify(
        X, np.array([2, 0, 1]), np.array([[3.0, 0], [1, 2], [0.5, 0.5]]), 1
    )
    assert got.shape == (3,) and got.tolist() == [0, 1, 2]


def test_three_outvote_a_wrong_label():
    X = np.array([[1.0], [1.4], [2.0], [2.5], [8.0], [9.0]])
    labels = np.array([0, 0, 1, 0, 1, 1])
    assert knn_classify(X, labels, np.array([[2.1]]), 1).tolist() == [1]
    assert knn_classify(X, labels, np.array([[2.1]]), 3).tolist() == [0]


def test_a_tied_vote_goes_to_the_closest():
    # Sorted by distance from 0: classes 2, 0, 0, 2. Both have two votes.
    X = np.array([[4.0], [1.0], [-2.0], [3.0]])
    assert knn_classify(X, np.array([2, 2, 0, 0]), np.array([[0.0]]), 4).tolist() == [2]


def test_the_closest_does_not_win_alone():
    # Classes 1, 0, 2, 2, 0 by distance: 0 and 2 are tied,
    # and 1 is out although it is closest.
    X = np.array([[1.0], [2], [3], [4], [5]])
    assert knn_classify(
        X, np.array([1, 0, 2, 2, 0]), np.array([[0.0]]), 5
    ).tolist() == [0]


def test_equal_distances_go_by_the_row():
    X = np.array([[1.0], [-1.0], [1.0], [-1.0]])
    assert knn_classify(X, np.array([3, 1, 2, 0]), np.array([[0.0]]), 1).tolist() == [3]
    assert knn_classify(
        X[::-1], np.array([3, 1, 2, 0]), np.array([[0.0]]), 3
    ).tolist() == [3]


def test_random_points_against_the_definition():
    rng = np.random.default_rng(0)
    for k in (1, 2, 4, 7, 30):
        # Whole coordinates give many equal distances and tied votes.
        X, queries = (
            rng.integers(0, 5, size=(30, 2)).astype(float),
            rng.integers(0, 5, size=(25, 2)).astype(float),
        )
        labels = rng.integers(0, 4, size=30)
        got = knn_classify(X, labels, queries, k)
        assert got.tolist() == [_by_hand(X, labels, q, k) for q in queries]


def test_all_examples_together_give_the_largest_class():
    rng = np.random.default_rng(1)
    labels = np.array([1] * 6 + [0] * 5)
    got = knn_classify(rng.normal(size=(11, 3)), labels, rng.normal(size=(8, 3)), 11)
    assert np.all(got == 1)


def test_nothing_that_is_passed_in_changes():
    rng = np.random.default_rng(2)
    X, labels, queries = (
        rng.normal(size=(9, 2)),
        rng.integers(0, 3, size=9),
        rng.normal(size=(4, 2)),
    )
    copies = X.copy(), labels.copy(), queries.copy()
    knn_classify(X, labels, queries, 3)
    assert all(np.array_equal(a, b) for a, b in zip((X, labels, queries), copies))
