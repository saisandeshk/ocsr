import numpy as np

from _load import load_solution

_module = load_solution(__file__)
mix_columns = _module.mix_columns
after_change = _module.after_change


def some(M, D, seed=0):
    rng = np.random.default_rng(seed)
    return rng.normal(size=(M, D)), rng.normal(size=D)


def test_a_mixture_of_two_columns_by_hand():
    A = np.array([[1.0, 10.0], [2.0, 20.0], [3.0, 30.0]])
    assert np.allclose(mix_columns(A, np.array([4.0, 0.5])), [9, 18, 27])


def test_a_single_one_picks_its_column():
    A, _ = some(4, 3)
    for j in range(3):
        assert np.allclose(mix_columns(A, np.eye(3)[j]), A[:, j])


def test_agrees_with_the_dot_products_of_the_rows():
    for M, D in ((2, 5), (5, 2), (3, 3), (1, 4), (4, 1)):
        A, x = some(M, D, seed=M)
        got = mix_columns(A, x)
        assert got.shape == (M,) and np.allclose(
            got, [sum(a * b for a, b in zip(row, x)) for row in A]
        )


def test_a_column_without_a_share_is_not_looked_at():
    A = np.array([[1.0, np.nan, 2.0], [3.0, np.inf, 4.0]])
    assert np.allclose(mix_columns(A, np.array([1.0, 0.0, 2.0])), [5, 11])


def test_one_input_changes():
    for M, D in ((2, 5), (5, 2)):
        A, x = some(M, D, seed=M + 9)
        for j in range(D):
            new = x.copy()
            new[j] += 0.7
            assert np.allclose(after_change(A @ x, A, j, 0.7), A @ new), (M, D, j)


def test_only_the_column_of_that_input_is_read():
    A = np.full((3, 4), np.nan)
    A[:, 1] = [1.0, 2.0, -1.0]
    assert np.allclose(
        after_change(np.array([10.0, 20.0, 30.0]), A, 1, 5.0), [15, 30, 25]
    )


def test_many_small_changes_lead_to_the_same_place():
    A, x = some(3, 6, seed=4)
    y = np.zeros(3)
    for j in range(6):
        y = after_change(y, A, j, x[j])
    assert np.allclose(y, mix_columns(A, x))


def test_whole_numbers_and_unchanged_inputs():
    A, x, y = np.array([[1, 2], [3, 4]]), np.array([1, 1]), np.array([3, 7])
    assert np.allclose(mix_columns(A, x), [3, 7])
    assert np.allclose(after_change(y, A, 0, 0.5), [3.5, 8.5])
    assert (A.tolist(), x.tolist(), y.tolist()) == ([[1, 2], [3, 4]], [1, 1], [3, 7])
