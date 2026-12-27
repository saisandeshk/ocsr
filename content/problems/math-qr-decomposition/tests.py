import numpy as np

from _load import load_solution

_module = load_solution(__file__)
qr_decompose = _module.qr_decompose
solve_with_qr = _module.solve_with_qr


def some(M, N, seed=0):
    return np.random.default_rng(seed).normal(size=(M, N))


def test_two_columns_by_hand():
    # (4, 3) is 4.8 along (0.6, 0.8) and 1.4 along (0.8, -0.6).
    Q, R = qr_decompose(np.array([[3.0, 4.0], [4.0, 3.0]]))
    assert np.allclose(Q, [[0.6, 0.8], [0.8, -0.6]])
    assert np.allclose(R, [[5, 4.8], [0, 1.4]])


def test_shapes_of_a_tall_matrix():
    Q, R = qr_decompose(some(6, 3))
    assert Q.shape == (6, 3) and R.shape == (3, 3)


def test_right_angles_a_triangle_and_the_matrix_again():
    for M, N in ((1, 1), (3, 3), (6, 2), (9, 5)):
        A = some(M, N, seed=M)
        Q, R = qr_decompose(A)
        assert np.allclose(Q.T @ Q, np.eye(N)) and np.allclose(Q @ R, A), (M, N)
        assert np.allclose(R, np.triu(R)) and (np.diag(R) > 0).all(), (M, N)


def test_agrees_with_numpy_up_to_the_sign():
    A = some(5, 4, seed=1)
    assert np.allclose(np.abs(qr_decompose(A)[1]), np.abs(np.linalg.qr(A)[1]))


def test_a_square_system_is_solved():
    A, x = some(5, 5, seed=2), np.array([1.0, -2.0, 0.0, 3.0, 0.5])
    assert np.allclose(solve_with_qr(A, A @ x), x)


def test_with_too_many_equations_it_comes_closest():
    A, b = some(8, 3, seed=3), some(8, 1, seed=4)[:, 0]
    x = solve_with_qr(A, b)
    assert x.shape == (3,) and np.allclose(x, np.linalg.lstsq(A, b, rcond=None)[0])


def test_whole_numbers_and_unchanged_inputs():
    A, b = np.array([[1, 0], [1, 1], [1, 2]]), np.array([1, 3, 5])
    assert np.allclose(solve_with_qr(A, b), [1, 2])
    assert A.tolist() == [[1, 0], [1, 1], [1, 2]] and b.tolist() == [1, 3, 5]
