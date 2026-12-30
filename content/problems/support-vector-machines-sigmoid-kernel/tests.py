import numpy as np

from _load import load_solution

mod = load_solution(__file__)
sigmoid_kernel, squared_distances, is_kernel = (
    mod.sigmoid_kernel,
    mod.squared_distances,
    mod.is_kernel,
)


def test_the_formula_for_two_rows():
    got = sigmoid_kernel(
        np.array([[1.0, 2.0]]), np.array([[0.5, 0.25]]), gamma=2.0, coef0=-1.0
    )
    assert np.allclose(got, [[np.tanh(1.0)]])


def test_each_row_meets_each_other_row():
    rng = np.random.default_rng(0)
    X, Z = rng.normal(size=(4, 3)), rng.normal(size=(6, 3))
    got = sigmoid_kernel(X, Z, 0.3, 0.2)
    assert got.shape == (4, 6) and np.allclose(
        got, [[np.tanh(0.3 * x @ z + 0.2) for z in Z] for x in X]
    )


def test_dot_products_give_the_ordinary_distances():
    X = np.random.default_rng(1).normal(size=(7, 3))
    want = [[((x - z) ** 2).sum() for z in X] for x in X]
    assert np.allclose(squared_distances(X @ X.T), want)


def test_the_sigmoid_of_one_and_two_has_a_distance_below_zero():
    X = np.array([[1.0], [2.0]])
    K = sigmoid_kernel(X, X)
    want = np.tanh(1) + np.tanh(4) - 2 * np.tanh(2)
    assert want < -0.1 and np.allclose(squared_distances(K), [[0, want], [want, 0]])
    assert is_kernel(K) is False


def test_dot_products_pass_although_most_eigenvalues_are_zero():
    X = 100 * np.random.default_rng(2).normal(size=(80, 2))
    assert (
        is_kernel(X @ X.T) is True
        and is_kernel(np.exp(-0.1 * squared_distances(X @ X.T) / 1e4)) is True
    )


def test_points_that_all_lie_at_zero_have_a_kernel():
    assert is_kernel(np.zeros((3, 3))) is True


def test_a_table_without_a_negative_distance_can_fail_too():
    # Three points that are as far from each other as possible,
    # and one that is close to all of them.
    K = np.array(
        [
            [1.0, -0.5, -0.5, 0.6],
            [-0.5, 1.0, -0.5, 0.6],
            [-0.5, -0.5, 1.0, 0.6],
            [0.6, 0.6, 0.6, 1.0],
        ]
    )
    assert (squared_distances(K) >= 0).all() and is_kernel(K) is False


def test_sums_and_products_pass_and_differences_need_not():
    rng = np.random.default_rng(3)
    X, Z = rng.normal(size=(2, 12, 3))
    A, B = X @ X.T, Z @ Z.T
    assert is_kernel(A + B) and is_kernel(A * B) and not is_kernel(A - B)


def test_a_small_negative_eigenvalue_counts_if_it_is_no_rounding():
    Q = np.linalg.qr(np.random.default_rng(4).normal(size=(5, 5)))[0]
    for low, want in ((-1e-6, False), (0.0, True), (1e-6, True)):
        K = Q @ np.diag([low, 1.0, 2.0, 3.0, 1000.0]) @ Q.T
        assert is_kernel((K + K.T) / 2) is want


def test_the_table_stays_as_it_is():
    K = np.array([[2.0, 1.0], [1.0, 3.0]])
    squared_distances(K)
    is_kernel(K)
    assert K.tolist() == [[2, 1], [1, 3]]
