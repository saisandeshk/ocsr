import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
kernel_pca_fit, kernel_pca_transform = mod.kernel_pca_fit, mod.kernel_pca_transform


def rbf(A, B, gamma=0.3):
    return np.exp(-gamma * ((A[:, None] - B) ** 2).sum(axis=2))


def same_up_to_sign(A, B):
    return A.shape == B.shape and np.allclose(
        A * np.sign((A * B).sum(axis=0)), B, atol=1e-7
    )


def data(seed, N=30, D=4):
    rng = np.random.default_rng(seed)
    return rng.normal(3, 1, size=(N, D)) * np.arange(1, D + 1), rng.normal(
        3, 1, size=(9, D)
    ) * np.arange(1, D + 1)


def test_three_points_on_a_line():
    X = np.array([[1.0], [2.0], [6.0]])
    K = X @ X.T
    got = kernel_pca_transform(K, K, kernel_pca_fit(K, 1))
    assert same_up_to_sign(got, np.array([[-2.0], [-1.0], [3.0]]))


def test_the_dot_product_gives_ordinary_pca():
    X, X_new = data(0)
    mean, V = X.mean(axis=0), np.linalg.svd(X - X.mean(axis=0), full_matrices=False)[2]
    K = X @ X.T
    a = kernel_pca_fit(K, 3)
    assert a.shape == (30, 3)
    assert same_up_to_sign(kernel_pca_transform(K, K, a), (X - mean) @ V[:3].T)
    assert same_up_to_sign(
        kernel_pca_transform(X_new @ X.T, K, a), (X_new - mean) @ V[:3].T
    )


def test_the_columns_of_a_known_space_give_the_same():
    # The kernel (x z) ** 2 for one column is the dot product of the squares.
    x = np.array([[-2.0], [-1.0], [0.0], [1.5]])
    K = (x @ x.T) ** 2
    got = kernel_pca_transform(K, K, kernel_pca_fit(K, 1))
    assert same_up_to_sign(got, x**2 - (x**2).mean())


def test_a_single_new_point_is_not_zero():
    X, X_new = data(1)
    K = rbf(X, X, 0.05)
    a = kernel_pca_fit(K, 2)
    all_at_once = kernel_pca_transform(rbf(X_new, X, 0.05), K, a)
    alone = np.vstack(
        [kernel_pca_transform(rbf(x[None], X, 0.05), K, a) for x in X_new]
    )
    assert np.allclose(alone, all_at_once) and np.abs(all_at_once).max() > 0.05


def test_the_axes_have_length_one_and_right_angles():
    X, _ = data(2)
    K = rbf(X, X)
    a = kernel_pca_fit(K, 4)
    centered = K - K.mean(axis=0) - K.mean(axis=1)[:, None] + K.mean()
    assert np.allclose(a.T @ centered @ a, np.eye(4))


def test_the_coordinates_lie_around_zero_and_shrink():
    X, _ = data(3)
    K = rbf(X, X)
    Y = kernel_pca_transform(K, K, kernel_pca_fit(K, 4))
    spread = (Y**2).sum(axis=0)
    assert np.allclose(Y.sum(axis=0), 0) and (np.diff(spread) < 0).all()


def test_inside_and_outside_are_the_first_axis():
    angle = np.arange(40) * np.pi / 20
    circle = np.column_stack([np.cos(angle), np.sin(angle)])
    X = np.vstack([circle, 4 * circle])
    K = rbf(X, X, 0.1)
    y = kernel_pca_transform(K, K, kernel_pca_fit(K, 1))[:, 0]
    y = y * np.sign(y[-1])
    assert y[:40].max() < y[40:].min()


def test_it_agrees_with_scikit_learn():
    decomposition = pytest.importorskip("sklearn.decomposition")
    X, X_new = data(4)
    K, K_new = rbf(X, X, 0.02), rbf(X_new, X, 0.02)
    model = decomposition.KernelPCA(3, kernel="rbf", gamma=0.02).fit(X)
    a = kernel_pca_fit(K, 3)
    assert same_up_to_sign(kernel_pca_transform(K, K, a), model.transform(X))
    assert same_up_to_sign(kernel_pca_transform(K_new, K, a), model.transform(X_new))


def test_the_tables_stay_as_they_are():
    X, X_new = data(5)
    K, K_new = rbf(X, X), rbf(X_new, X)
    copies = K.copy(), K_new.copy()
    kernel_pca_transform(K_new, K, kernel_pca_fit(K, 2))
    assert np.array_equal(K, copies[0]) and np.array_equal(K_new, copies[1])
