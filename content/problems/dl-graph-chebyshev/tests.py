import numpy as np

from _load import load_solution

mod = load_solution(__file__)
scaled_laplacian, chebyshev_conv = mod.scaled_laplacian, mod.chebyshev_conv


def ring(N):
    return np.roll(np.eye(N), 1, axis=0) + np.roll(np.eye(N), -1, axis=0)


def some_graph(N, seed):
    A = np.triu(np.random.default_rng(seed).random((N, N)) < 0.3, 1).astype(
        float
    ) + np.triu(ring(N), 1)
    A = np.minimum(A, 1)
    return A + A.T


def test_two_nodes_by_hand():
    # L is [[1, -1], [-1, 1]] with the eigenvalues 0 and 2.
    assert np.allclose(
        scaled_laplacian(np.array([[0.0, 1], [1, 0]])), [[0, -1], [-1, 0]]
    )


def test_a_triangle_has_its_own_largest_eigenvalue():
    # L has 1 on the diagonal and -1/2 beside it: the eigenvalues are 0, 3/2, 3/2.
    got = scaled_laplacian(np.ones((3, 3)) - np.eye(3))
    assert np.allclose(np.diag(got), 1 / 3) and np.isclose(got[0, 1], -2 / 3)


def test_the_eigenvalues_go_from_minus_one_to_one():
    for seed in range(4):
        L = scaled_laplacian(some_graph(11, seed))
        values = np.linalg.eigvalsh(L)
        assert np.allclose(L, L.T) and np.allclose([values[0], values[-1]], [-1, 1])


def test_the_degree_zero_looks_at_each_node_alone():
    X, W = np.arange(8.0).reshape(4, 2), np.array([[[1.0, 0, 2], [0, 1, -1]]])
    assert np.allclose(chebyshev_conv(X, scaled_laplacian(ring(4)), W), X @ W[0])


def test_the_first_four_polynomials_are_the_right_ones():
    X, L = (
        np.random.default_rng(0).normal(size=(7, 1)),
        scaled_laplacian(some_graph(7, 1)),
    )
    I = np.eye(7)
    T = [I, L, 2 * L @ L - I, 4 * L @ L @ L - 3 * L]
    for k in range(4):
        W = np.zeros((4, 1, 1))
        W[k] = 1
        assert np.allclose(chebyshev_conv(X, L, W), T[k] @ X)


def test_it_is_a_filter_of_the_eigenvectors():
    rng = np.random.default_rng(1)
    X, L, W = (
        rng.normal(size=(9, 3)),
        scaled_laplacian(some_graph(9, 2)),
        rng.normal(size=(6, 3, 2)),
    )
    values, U = np.linalg.eigh(L)
    waves = np.cos(np.arange(6)[:, None] * np.arccos(np.clip(values, -1, 1)))
    want = sum(U @ (waves[k][:, None] * (U.T @ X)) @ W[k] for k in range(6))
    got = chebyshev_conv(X, L, W)
    assert got.shape == (9, 2) and np.allclose(got, want)


def test_a_filter_of_degree_k_reaches_k_edges_far():
    pulse, L = np.eye(15)[:, :1], scaled_laplacian(ring(15))
    for K in range(5):
        out = chebyshev_conv(pulse, L, np.ones((K + 1, 1, 1)))[:, 0]
        away = np.minimum(np.arange(15), 15 - np.arange(15))
        assert np.allclose(out[away > K], 0) and np.all(np.abs(out[away == K]) > 0.5)


def test_a_large_graph_is_no_problem():
    class Counted(np.ndarray):
        squares = 0

        def __matmul__(self, other):
            if np.ndim(other) == 2 and self.shape == np.shape(other) == (300, 300):
                Counted.squares += 1
            return np.asarray(self) @ np.asarray(other)

    L = scaled_laplacian(ring(300)).view(Counted)
    out = chebyshev_conv(np.ones((300, 1)), L, np.ones((30, 1, 1)))
    # All ones is the eigenvector of a ring for the eigenvalue -1,
    # and T_k(-1) is 1 or -1 in turn.
    assert np.allclose(out, 0) and Counted.squares == 0
