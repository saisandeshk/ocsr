import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
lle_weights, lle_embedding = mod.lle_weights, mod.lle_embedding


def curve(n=60):
    t = np.linspace(0, 1.5 * np.pi, n)
    return 10 * np.column_stack([np.cos(t), np.sin(t)]), t


def test_a_point_in_the_middle_is_half_of_each():
    W = lle_weights(np.array([[0.0], [1.0], [2.0], [50.0]]), 2)
    assert np.allclose(W[1], [0.5, 0, 0.5, 0])


def test_only_the_nearest_have_weights_and_they_add_up_to_one():
    X = np.random.default_rng(0).normal(size=(25, 3))
    W = lle_weights(X, 5)
    d = ((X[:, None] - X) ** 2).sum(axis=2)
    assert W.shape == (25, 25) and np.allclose(W.sum(axis=1), 1)
    for i in range(25):
        assert set(np.flatnonzero(W[i])) == set(
            sorted(range(25), key=lambda j: d[i, j])[1:6]
        )


def test_the_mix_is_the_best_one():
    rng = np.random.default_rng(1)
    X = rng.normal(size=(12, 6))
    W = lle_weights(X, 4, reg=1e-12)
    for i in (0, 5, 11):
        near = np.flatnonzero(W[i])
        best = np.linalg.norm(X[i] - W[i] @ X)
        for _ in range(200):
            w = W[i, near] + 0.1 * rng.normal(size=4)
            assert best <= np.linalg.norm(X[i] - (w / w.sum()) @ X[near]) + 1e-9


def test_the_weights_solve_the_system_with_its_addition():
    X = np.array([[0.0, 0.0], [1.0, 0.0], [0.0, 2.0], [1.0, 1.0]])
    G = np.array([[1.0, 0, 1], [0, 4, 2], [1, 2, 2]])  # for the first point
    w = np.linalg.solve(G + 0.1 * 7 * np.eye(3), np.ones(3))
    assert np.allclose(lle_weights(X, 3, reg=0.1)[0], [0, *(w / w.sum())])


def test_moving_turning_and_enlarging_change_nothing():
    rng = np.random.default_rng(2)
    X = rng.normal(size=(20, 3))
    Q = np.linalg.qr(rng.normal(size=(3, 3)))[0]
    assert np.allclose(
        lle_weights(X, 6), lle_weights(1000 * X @ Q + [5, -3, 100], 6), atol=1e-6
    )


def test_the_map_has_columns_of_length_one_around_zero():
    X = np.random.default_rng(3).normal(size=(30, 4))
    Y = lle_embedding(lle_weights(X, 6), 3)
    assert (
        Y.shape == (30, 3)
        and np.allclose(Y.T @ Y, np.eye(3))
        and np.allclose(Y.sum(axis=0), 0, atol=1e-6)
    )


def test_the_eigenvectors_have_the_smallest_errors():
    W = lle_weights(np.random.default_rng(4).normal(size=(20, 3)), 5)
    Y = lle_embedding(W, 2)
    values = np.linalg.eigvalsh((np.eye(20) - W).T @ (np.eye(20) - W))
    assert np.allclose(((Y - W @ Y) ** 2).sum(axis=0), values[1:3])


def test_a_bent_line_is_laid_out_in_its_order():
    X, _ = curve()
    y = lle_embedding(lle_weights(X, 4), 1)[:, 0]
    steps = np.diff(y)
    assert (steps > 0).all() or (steps < 0).all()


def test_the_weights_agree_with_scikit_learn():
    module = pytest.importorskip("sklearn.manifold._locally_linear")
    X = np.random.default_rng(5).normal(size=(30, 3))
    assert np.allclose(
        lle_weights(X, 7), module.barycenter_kneighbors_graph(X, 7).toarray()
    )
