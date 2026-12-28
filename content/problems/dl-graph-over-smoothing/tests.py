import numpy as np

from _load import load_solution

mod = load_solution(__file__)
propagate, roughness, normalize = mod.propagate, mod.roughness, mod.normalize


def some_graph(N, seed):
    A = np.triu(np.random.default_rng(seed).random((N, N)) < 0.3, 2).astype(
        float
    ) + np.eye(N, k=1)
    return A + A.T


def test_two_nodes_by_hand():
    A, X = np.array([[0.0, 1], [1, 0]]), np.array([[1.0, 0.0], [5.0, 2.0]])
    H = propagate(X, A, 2, 0.0)
    assert H.shape == (3, 2, 2) and np.allclose(H[0], X) and np.allclose(H[1:], [3, 1])
    H = propagate(X, A, 2, 0.5)
    assert np.allclose(H[1], [[2, 0.5], [4, 1.5]]) and np.allclose(H[2], H[1])


def test_the_original_comes_back_in_every_round():
    A, X = some_graph(7, 0), np.random.default_rng(1).normal(size=(7, 3))
    H, A_hat = propagate(X, A, 5, 0.3), normalize(A)
    for t in range(5):
        assert np.allclose(H[t + 1], 0.7 * A_hat @ H[t] + 0.3 * X)
    assert np.allclose(propagate(X, A, 4, 1.0), X)


def test_the_roughness_of_a_chain_by_hand():
    A = np.array([[0.0, 1, 0], [1, 0, 1], [0, 1, 0]])
    H = np.array([[np.sqrt(2)], [3 * np.sqrt(3)], [0.0]])
    assert np.isclose(roughness(H, A), (1 - 3) ** 2 + (3 - 0) ** 2)
    assert np.isclose(
        roughness(H, 2 * A),
        2 * ((np.sqrt(2 / 3) - 3 * np.sqrt(3 / 5)) ** 2 + (3 * np.sqrt(3 / 5)) ** 2),
    )


def test_the_roughness_is_a_product_with_the_matrix():
    A, H = some_graph(9, 2), np.random.default_rng(3).normal(size=(9, 4))
    assert np.isclose(roughness(H, A), np.trace(H.T @ (np.eye(9) - normalize(A)) @ H))


def test_no_edge_is_left_with_a_difference():
    A, X = some_graph(8, 4), np.random.default_rng(5).normal(size=(8, 2))
    H, root = propagate(X, A, 400, 0.0), np.sqrt(1 + A.sum(axis=1, keepdims=True))
    assert roughness(root * np.array([[2.0, -7.0]]), A) < 1e-25
    assert np.allclose(H[-1], root @ (root.T @ X) / (root**2).sum())


def test_the_second_eigenvalue_is_the_limit_of_every_round():
    A, X = some_graph(10, 6), np.random.default_rng(7).normal(size=(10, 3))
    second = np.sort(np.abs(np.linalg.eigvalsh(normalize(A))))[-2]
    rough = np.array([roughness(h, A) for h in propagate(X, A, 30, 0.0)])
    assert np.all(rough[1:] <= rough[:-1] * second**2 * (1 + 1e-9))


def test_with_the_original_it_ends_in_the_state_of_the_formula():
    A, X = some_graph(8, 8), np.random.default_rng(9).normal(size=(8, 2))
    before = X.copy()
    H = propagate(X, A, 300, 0.2)
    assert np.allclose(H[-1], 0.2 * np.linalg.solve(np.eye(8) - 0.8 * normalize(A), X))
    assert roughness(H[-1], A) > 0.01 and np.array_equal(X, before)
