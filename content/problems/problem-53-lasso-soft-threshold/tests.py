import numpy as np

from _load import load_solution

_module = load_solution(__file__)
soft_threshold, lasso = _module.soft_threshold, _module.lasso


def _loss(X, y, w, reg):
    return np.sum((y - X @ w) ** 2) / (2 * len(y)) + reg * np.abs(w).sum()


def _random(seed=0, N=60, d=8):
    rng = np.random.default_rng(seed)
    X = rng.normal(size=(N, d)) @ rng.normal(
        size=(d, d)
    )  # columns that resemble each other
    return X, X @ np.where(np.arange(d) < 3, 2.0, 0.0) + rng.normal(size=N)


def test_soft_threshold_by_hand():
    assert np.allclose(
        soft_threshold(np.array([[-3.0, -1.0], [0.4, 2.5]]), 1.0), [[-2, 0], [0, 1.5]]
    )
    assert soft_threshold(-7.0, 2.0) == -5 and soft_threshold(1.5, 0.0) == 1.5


def test_a_single_column_has_a_formula():
    # x*x / N = 2.5 and x*y / N = 5.5, so w = (5.5 - 0.5) / 2.5.
    X, y = np.array([[1.0], [2.0]]), np.array([3.0, 4.0])
    assert np.allclose(lasso(X, y, 0.5, 1), [2])
    assert np.allclose(lasso(X, y, 0.0, 1), [2.2]) and lasso(X, y, 6.0, 3).tolist() == [
        0
    ]


def test_columns_at_right_angles_need_one_round():
    Q = (
        np.linalg.qr(np.random.default_rng(1).normal(size=(9, 4)))[0] * 3
    )  # columns with x*x / N = 1
    y = np.random.default_rng(2).normal(size=9) * 4
    assert np.allclose(lasso(Q, y, 0.3, 1), soft_threshold(Q.T @ y / 9, 0.3))


def test_newest_values_are_used():
    # Two equal columns: the first takes everything, and nothing is left for the second.
    x = np.array([1.0, -2.0, 3.0])
    got = lasso(np.column_stack([x, x]), 2 * x, 0.7, 1)
    assert np.allclose(got, [2 - 0.7 / (14 / 3), 0])


def test_no_pull_is_left_at_the_end():
    # At the best point, |x_j * r| / N is reg for the columns in use,
    # with the sign of w, and at most reg else.
    for seed in range(3):
        X, y = _random(seed)
        w = lasso(X, y, 0.4, 3000)
        pull = X.T @ (y - X @ w) / len(y)
        used = w != 0
        assert 0 < used.sum() < 8
        assert np.allclose(pull[used], 0.4 * np.sign(w[used]), atol=1e-6)
        assert np.all(np.abs(pull) <= 0.4 + 1e-6)


def test_the_loss_never_rises():
    X, y = _random(3)
    losses = [_loss(X, y, lasso(X, y, 0.4, n), 0.4) for n in range(12)]
    assert (
        all(b <= a + 1e-12 for a, b in zip(losses, losses[1:]))
        and losses[-1] < losses[0]
    )


def test_a_strong_penalty_leaves_nothing():
    X, y = _random(4)
    limit = np.abs(X.T @ y).max() / len(y)
    assert np.count_nonzero(lasso(X, y, 1.001 * limit, 20)) == 0
    assert np.count_nonzero(lasso(X, y, 0.99 * limit, 1)) >= 1


def test_without_a_penalty_it_is_least_squares():
    X, y = _random(5, N=80, d=4)
    assert np.allclose(
        lasso(X, y, 0.0, 5000), np.linalg.lstsq(X, y, rcond=None)[0], atol=1e-5
    )


def test_an_empty_column_and_unchanged_arguments():
    X, y = _random(6)
    X[:, 2] = 0
    copies = X.copy(), y.copy()
    with np.errstate(all="raise", under="ignore"):
        w = lasso(X, y, 0.1, 10)
    assert w[2] == 0 and np.all(np.isfinite(w))
    assert np.array_equal(X, copies[0]) and np.array_equal(y, copies[1])
    lasso(X, np.round(y).astype(int), 0.1, 2)  # whole numbers are fine
