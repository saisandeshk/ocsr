import warnings

import numpy as np

from _load import load_solution

_module = load_solution(__file__)
knn_predict = _module.knn_predict


def test_one_neighbor_gives_its_value():
    got = knn_predict(
        np.array([[0.0], [5.0]]), np.array([7.0, 3.0]), np.array([[1.0], [4.0]]), 1
    )
    assert got.shape == (2,) and np.allclose(got, [7, 3])


def test_weights_by_hand():
    # Distances 1 and 3: (12 / 1 + 4 / 3) / (1 + 1 / 3) = 10.
    assert np.allclose(
        knn_predict(
            np.array([[0.0], [4.0]]), np.array([12.0, 4.0]), np.array([[1.0]]), 2
        ),
        [10],
    )


def test_the_distance_is_not_squared():
    # A triangle with the sides 3, 4 and 5, and an example at the distance 10
    # along the axis.
    X, y = np.array([[3.0, 4.0], [10.0, 0.0]]), np.array([0.0, 3.0])
    assert np.allclose(knn_predict(X, y, np.array([[0.0, 0.0]]), 2), [1])


def test_a_known_point_gives_its_own_value():
    rng = np.random.default_rng(0)
    X, y = rng.normal(size=(20, 3)), rng.normal(size=20)
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        for k in (1, 4, 20):
            assert np.allclose(knn_predict(X, y, X, k), y)


def test_a_point_that_was_seen_twice():
    X, y = np.array([[1.0], [2.0], [1.0], [0.0]]), np.array([10.0, 99.0, 30.0, 99.0])
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        assert np.allclose(
            knn_predict(X, y, np.array([[1.0], [1.5]]), 3), [20, (10 + 30 + 99) / 3]
        )


def test_queries_against_plain_loops():
    rng = np.random.default_rng(1)
    X, y, queries = (
        rng.normal(size=(15, 2)),
        rng.normal(size=15),
        rng.normal(size=(6, 2)),
    )
    want = []
    for q in queries:
        near = sorted((np.sqrt(((x - q) ** 2).sum()), v) for x, v in zip(X, y))[:4]
        want.append(sum(v / d for d, v in near) / sum(1 / d for d, _ in near))
    assert np.allclose(knn_predict(X, y, queries, 4), want)


def test_the_unit_of_length_does_not_matter():
    rng = np.random.default_rng(2)
    X, y, queries = (
        rng.normal(size=(15, 2)),
        rng.normal(size=15),
        rng.normal(size=(6, 2)),
    )
    want = knn_predict(X, y, queries, 3)
    assert np.allclose(knn_predict(1e-9 * X, y, 1e-9 * queries, 3), want)
    assert np.allclose(knn_predict(1e9 * X, y, 1e9 * queries, 3), want)


def test_equal_distances_go_by_the_row():
    X, y = np.array([[1.0], [-1.0], [1.0]]), np.array([5.0, 6.0, 7.0])
    assert np.allclose(knn_predict(X, y, np.array([[0.0]]), 2), [5.5])


def test_no_answer_beyond_the_neighbors():
    X, y = np.array([[1.0], [2.0], [3.0]]), np.array([10.0, 20.0, 30.0])
    got = knn_predict(X, y, np.array([[50.0], [-50.0]]), 3)
    assert np.all(got > 10) and np.all(got < 30)
