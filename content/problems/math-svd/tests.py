import numpy as np

from _load import load_solution

svd_by_hand = load_solution(__file__).svd_by_hand


def some(M, N, seed=0):
    return np.random.default_rng(seed).normal(size=(M, N))


def test_a_stretch_along_the_axes():
    U, s, Vt = svd_by_hand(np.array([[2.0, 0.0], [0.0, -5.0]]))
    assert np.allclose(s, [5, 2])
    assert np.allclose(np.abs(Vt), [[0, 1], [1, 0]]) and np.allclose(
        np.abs(U), [[0, 1], [1, 0]]
    )


def test_a_single_column_is_its_length_and_direction():
    U, s, Vt = svd_by_hand(np.array([[3.0], [0.0], [4.0]]))
    assert np.allclose(s, [5]) and np.allclose(U[:, 0] * Vt[0, 0], [0.6, 0, 0.8])


def test_the_shapes_of_a_tall_matrix():
    U, s, Vt = svd_by_hand(some(6, 3))
    assert U.shape == (6, 3) and s.shape == (3,) and Vt.shape == (3, 3)


def test_the_three_parts_give_the_matrix_again():
    for M, N in ((2, 2), (5, 3), (4, 4), (9, 2)):
        A = some(M, N, seed=M)
        U, s, Vt = svd_by_hand(A)
        assert np.allclose(U @ np.diag(s) @ Vt, A), (M, N)


def test_both_turns_have_right_angles():
    U, _, Vt = svd_by_hand(some(7, 4, seed=1))
    assert np.allclose(U.T @ U, np.eye(4)) and np.allclose(Vt @ Vt.T, np.eye(4))


def test_the_values_agree_with_numpy_and_fall():
    for seed in range(5):
        A = some(6, 4, seed=seed)
        s = svd_by_hand(A)[1]
        assert (
            np.allclose(s, np.linalg.svd(A, compute_uv=False))
            and (np.diff(s) <= 0).all()
        )


def test_nothing_is_stretched_more_than_by_the_first_value():
    A = some(5, 3, seed=2)
    _, s, Vt = svd_by_hand(A)
    x = np.random.default_rng(3).normal(size=(3, 500))
    stretch = np.linalg.norm(A @ x, axis=0) / np.linalg.norm(x, axis=0)
    assert stretch.max() <= s[0] + 1e-12 and stretch.min() >= s[-1] - 1e-12
    assert np.isclose(np.linalg.norm(A @ Vt[0]), s[0])


def test_the_matrix_stays_as_it_was():
    A = some(3, 2)
    before = A.copy()
    svd_by_hand(A)
    assert np.array_equal(A, before)
