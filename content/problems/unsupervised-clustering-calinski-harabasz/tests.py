import warnings

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
calinski_harabasz, davies_bouldin = mod.calinski_harabasz, mod.davies_bouldin


import numpy as np
import pytest

LINE = np.array([[0.0], [2.0], [10.0], [12.0]])


def cloud(seed, sizes=(10, 25, 5), D=3):
    rng = np.random.default_rng(seed)
    labels = rng.permutation(np.repeat(np.arange(len(sizes)), sizes))
    return rng.normal(size=(len(labels), D)) + 2 * rng.normal(size=(len(sizes), D))[
        labels
    ], labels


def test_two_pairs_on_a_line():
    labels = np.array([0, 0, 1, 1])
    # Centers 1, 11 and 6: 2 * 25 + 2 * 25 = 100 between, 4 inside over 4 - 2.
    assert calinski_harabasz(LINE, labels) == pytest.approx(50)
    assert davies_bouldin(LINE, labels) == pytest.approx(2 / 10)
    assert (
        type(calinski_harabasz(LINE, labels))
        is type(davies_bouldin(LINE, labels))
        is float
    )


def test_mixed_pairs_are_judged_badly():
    labels = np.array([0, 1, 0, 1])
    assert calinski_harabasz(LINE, labels) == pytest.approx(
        4 / (100 / 2)
    ) and davies_bouldin(LINE, labels) == pytest.approx(5)


def test_the_worst_neighbor_counts():
    # Three groups of width 1 at 0, 10 and 14.
    # The ratios of the worst neighbors: 0.2, 0.5, 0.5.
    X = np.array([[-1.0], [1.0], [9.0], [11.0], [13.0], [15.0]])
    assert davies_bouldin(X, np.array([0, 0, 1, 1, 2, 2])) == pytest.approx(1.2 / 3)


def test_the_names_of_the_groups_do_not_matter():
    X, labels = cloud(0)
    names = np.array([40, -7, 3])[labels]
    assert calinski_harabasz(X, names) == pytest.approx(calinski_harabasz(X, labels))
    assert davies_bouldin(X, names) == pytest.approx(davies_bouldin(X, labels))


def test_points_on_their_centers_are_perfect():
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        assert calinski_harabasz(
            np.array([[0.0], [0.0], [5.0]]), np.array([0, 0, 1])
        ) == float("inf")


def test_too_few_or_too_many_groups_are_refused():
    for f in (calinski_harabasz, davies_bouldin):
        for labels in (np.zeros(4), np.arange(4)):
            with pytest.raises(ValueError):
                f(LINE, labels)


def test_four_heaps_are_best_divided_into_four():
    rng = np.random.default_rng(1)
    heap = np.arange(80) % 4
    X = 10 * np.array([[0, 0], [1, 0], [0, 1], [1, 1]])[heap] + rng.normal(size=(80, 2))
    halves, split = heap // 2, np.where((heap == 0) & (X[:, 0] > 0), 4, heap)
    assert calinski_harabasz(X, heap) > max(
        calinski_harabasz(X, halves), calinski_harabasz(X, split)
    )
    assert davies_bouldin(X, heap) < min(
        davies_bouldin(X, halves), davies_bouldin(X, split)
    )


def test_a_ring_around_a_heap_fools_both():
    angle = np.arange(60) * np.pi / 30
    ring = 5 * np.column_stack([np.cos(angle), np.sin(angle)])
    X = np.vstack([ring, 0.05 * ring[::3] + [0.01, 0.0]])
    right, cut = np.repeat([0, 1], [60, 20]), (X[:, 0] > 0).astype(int)
    assert calinski_harabasz(X, right) < 1 < calinski_harabasz(
        X, cut
    ) and davies_bouldin(X, right) > 10 * davies_bouldin(X, cut)


def test_it_agrees_with_scikit_learn():
    metrics = pytest.importorskip("sklearn.metrics")
    X, labels = cloud(2)
    assert calinski_harabasz(X, labels) == pytest.approx(
        metrics.calinski_harabasz_score(X, labels)
    )
    assert davies_bouldin(X, labels) == pytest.approx(
        metrics.davies_bouldin_score(X, labels)
    )
