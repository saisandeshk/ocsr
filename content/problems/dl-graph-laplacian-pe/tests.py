import numpy as np

from _load import load_solution

mod = load_solution(__file__)
laplacian_pe, two_sides, random_signs = (
    mod.laplacian_pe,
    mod.two_sides,
    mod.random_signs,
)


def chain(N):
    return np.eye(N, k=1) + np.eye(N, k=-1)


def some_graph(N, seed):
    A = np.triu(np.random.default_rng(seed).random((N, N)) < 0.3, 2).astype(float)
    return A + A.T + chain(N)


def test_the_positions_in_a_chain_are_waves():
    N = 8
    root = np.sqrt(chain(N).sum(axis=1))
    pe = laplacian_pe(chain(N), 4)
    assert pe.shape == (N, 4)
    for k in range(4):
        wave = root * np.cos(np.pi * (k + 1) * np.arange(N) / (N - 1))
        wave /= np.linalg.norm(wave)
        assert np.allclose(pe[:, k], wave) or np.allclose(pe[:, k], -wave)


def test_the_columns_are_eigenvectors_from_slow_to_fast():
    A = some_graph(10, 0)
    d = A.sum(axis=1)
    pe, eigenvalues = laplacian_pe(A, 9), []
    for u in pe.T:
        v = u / np.sqrt(d)
        change = sum(A[i, j] * (v[i] - v[j]) ** 2 for i in range(10) for j in range(i))
        assert np.allclose(u - A @ v / np.sqrt(d), change * u)
        eigenvalues.append(change)
    assert np.allclose(pe.T @ pe, np.eye(9)) and np.all(np.diff(eigenvalues) >= 0)


def test_the_first_eigenvector_is_left_out():
    A = some_graph(9, 1)
    assert np.allclose(np.sqrt(A.sum(axis=1)) @ laplacian_pe(A, 3), 0)


def test_missing_columns_are_zero():
    pe = laplacian_pe(chain(3), 5)
    assert (
        pe.shape == (3, 5)
        and np.all(pe[:, 2:] == 0)
        and np.allclose((pe[:, :2] ** 2).sum(axis=0), 1)
    )


def test_the_cut_goes_through_the_only_bridge():
    # Two groups of five in which everybody knows everybody, and one edge from 4 to 5.
    A = np.zeros((10, 10))
    A[:5, :5] = A[5:, 5:] = 1
    A[4, 5] = A[5, 4] = 1
    np.fill_diagonal(A, 0)
    assert np.array_equal(two_sides(A), np.arange(10) < 5)


def test_node_zero_is_always_on_its_own_side():
    A = np.zeros((8, 8))
    A[:4, :4] = A[4:, 4:] = 1
    A[0, 4] = A[4, 0] = 1
    np.fill_diagonal(A, 0)
    for seed in range(6):
        p = np.random.default_rng(seed).permutation(8)
        assert np.array_equal(two_sides(A[p][:, p]), (p < 4) == (p[0] < 4))


def test_whole_columns_change_their_sign():
    pe, rng = np.random.default_rng(0).normal(size=(6, 4)), np.random.default_rng(1)
    before, seen = pe.copy(), set()
    for _ in range(200):
        ratio = random_signs(pe, rng) / pe
        assert np.all(ratio == ratio[0]) and np.all(np.abs(ratio) == 1)
        seen.add(tuple(ratio[0]))
    assert len(seen) == 16 and np.array_equal(pe, before)
