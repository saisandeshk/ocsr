import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
kernel_pegasos, scores = mod.kernel_pegasos, mod.scores


def ring(seed, n=80):
    rng = np.random.default_rng(seed)
    y = rng.permutation(np.repeat([-1, 1], n // 2))
    angle, radius = (
        rng.uniform(0, 2 * np.pi, n),
        np.where(y == 1, 1.0, 3.0) + 0.2 * rng.normal(size=n),
    )
    return radius[:, None] * np.column_stack([np.cos(angle), np.sin(angle)]), y


def rbf(X, Z, gamma=1.0):
    return np.exp(-gamma * ((X[:, None] - Z) ** 2).sum(axis=2))


def test_the_first_row_is_always_in_trouble():
    a = kernel_pegasos(np.eye(3), np.array([1, -1, 1]), 0.5, 1)
    assert a.tolist() == [1, 0, 0] and a.dtype == float


def test_no_steps_give_zeros():
    assert kernel_pegasos(np.eye(3), np.array([1, -1, 1]), 0.5, 0).tolist() == [0, 0, 0]


def test_six_steps_followed_by_hand():
    # Three rows that do not see each other, with lam = 0.5.
    # The score of row i is a_i * y_i / (t / 2).
    # t = 1, 2, 3: all zero, count. t = 4: 1 / 2 < 1, count. t = 5: 1 / 2.5.
    # t = 6: 1 / 3.
    y = np.array([1, -1, 1])
    assert kernel_pegasos(np.eye(3), y, 0.5, 4).tolist() == [2, 1, 1]
    assert kernel_pegasos(np.eye(3), y, 0.5, 6).tolist() == [2, 2, 2]
    # With a kernel of 4 on the diagonal: 4 * 1 / 2 is 2 at t = 4, and so on.
    # Nobody is in trouble again.
    assert kernel_pegasos(4 * np.eye(3), y, 0.5, 6).tolist() == [1, 1, 1]


def test_a_score_of_exactly_one_is_enough():
    # t = 3: a = 1, and 1 * 1.5 / (0.5 * 3) is 1.
    assert kernel_pegasos(1.5 * np.eye(2), np.array([1, -1]), 0.5, 3).tolist() == [1, 1]


def test_it_follows_gradient_descent_on_the_weights():
    rng = np.random.default_rng(0)
    X, y, lam = rng.normal(size=(12, 3)), np.where(rng.random(12) < 0.5, 1, -1), 0.3
    w = np.zeros(3)
    for t in range(1, 101):
        i = (t - 1) % 12
        trouble = (
            y[i] * (w * (t - 1) / t) @ X[i] < 1
        )  # the counts are divided by lam * t, and not lam * (t - 1)
        w = (1 - 1 / t) * w + trouble * y[i] * X[i] / (lam * t)
    a = kernel_pegasos(X @ X.T, y, lam, 100)
    new = rng.normal(size=(5, 3))
    assert np.allclose(scores(new @ X.T, a, y, lam, 100), new @ w)


def test_the_scores_have_one_entry_for_each_new_point():
    a, y = np.array([2.0, 0.0, 1.0]), np.array([1, -1, -1])
    got = scores(
        np.array([[1.0, 9.0, 0.5], [0.0, 9.0, 1.0]]), a, y, lam=0.5, iterations=4
    )
    assert np.allclose(got, [0.75, -0.5])


def test_new_points_of_heap_and_ring_are_told_apart():
    X, y = ring(1)
    X_new, y_new = ring(2)
    a = kernel_pegasos(rbf(X, X), y, 0.01, 1500)
    assert (np.sign(scores(rbf(X_new, X), a, y, 0.01, 1500)) == y_new).mean() > 0.97


def test_rows_that_were_never_in_trouble_can_go():
    X, y = ring(3)
    a = kernel_pegasos(rbf(X, X), y, 0.01, 1500)
    keep = a > 0
    assert 0 < keep.sum() < 70
    X_new = ring(4)[0]
    all_rows = scores(rbf(X_new, X), a, y, 0.01, 1500)
    assert np.allclose(
        scores(rbf(X_new, X[keep]), a[keep], y[keep], 0.01, 1500), all_rows
    )


def test_it_draws_nearly_the_same_border_as_scikit_learn():
    svm = pytest.importorskip("sklearn.svm")
    X, y = ring(5)
    a = kernel_pegasos(rbf(X, X), y, 0.01, 4000)
    model = svm.SVC(gamma=1.0, C=1 / (0.01 * len(y))).fit(X, y)
    grid = np.random.default_rng(6).uniform(-3, 3, size=(500, 2))
    assert (
        np.sign(scores(rbf(grid, X), a, y, 0.01, 4000)) == model.predict(grid)
    ).mean() > 0.9


def test_the_kernel_and_the_labels_stay():
    X, y = ring(7, n=20)
    K, labels = rbf(X, X), y.copy()
    kernel_pegasos(K, y, 0.1, 50)
    assert np.array_equal(K, rbf(X, X)) and np.array_equal(y, labels)
