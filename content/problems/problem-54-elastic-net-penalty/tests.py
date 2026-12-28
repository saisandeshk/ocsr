import numpy as np

from _load import load_solution

_module = load_solution(__file__)
shrink, elastic_net = _module.shrink, _module.elastic_net
lasso = load_solution("problem-53-lasso-soft-threshold").lasso


def _loss(X, y, w, l1, l2):
    return (
        np.sum((y - X @ w) ** 2) / (2 * len(y))
        + l1 * np.abs(w).sum()
        + l2 / 2 * np.sum(w * w)
    )


def _random(seed=0, N=50, d=6):
    rng = np.random.default_rng(seed)
    X = rng.normal(size=(N, d))
    return X, X @ np.array([2.0, -1, 0, 0, 0, 0.5]) + rng.normal(size=N)


def test_shrinking_by_hand():
    # Moved by 0.5 * 2 = 1, then divided by 1 + 0.5 * 6 = 4.
    assert np.allclose(
        shrink(np.array([[9.0, -5.0], [0.9, -1.0]]), 0.5, 2.0, 6.0), [[2, -1], [0, 0]]
    )


def test_shrinking_finds_the_lowest_point():
    grid = np.linspace(-4, 4, 80001)
    for z in (-3.0, -0.4, 0.3, 2.0):
        cost = (grid - z) ** 2 / (2 * 0.7) + 1.1 * np.abs(grid) + 0.5 / 2 * grid**2
        assert np.isclose(
            shrink(np.array([z]), 0.7, 1.1, 0.5)[0], grid[cost.argmin()], atol=2e-4
        )


def test_one_round_by_hand():
    # N = 2 and s = 2, so the learning rate is 1/2.
    # The gradient at 0 is -(2 * 6) / 2 = -6, so z = 3.
    X, y = np.array([[2.0], [0.0]]), np.array([6.0, 1.0])
    assert np.allclose(
        elastic_net(X, y, 1.0, 3.0, np.array([0.0]), 1), [(3 - 0.5) / 2.5]
    )


def test_the_steepest_direction_sets_the_step():
    # The singular values are 3 and 1, so the learning rate is 2/9.
    # The gradient at 0 is -4.5 for both, so z = 1.
    X, y = np.array([[3.0, 0], [0, 1]]), np.array([3.0, 9.0])
    assert np.allclose(elastic_net(X, y, 0.9, 4.5, np.zeros(2), 1), [0.4, 0.4])


def test_equal_columns_share_from_every_start():
    rng = np.random.default_rng(1)
    a, b = rng.normal(size=(2, 80))
    X, y = np.column_stack([a, b, a]), 3 * a
    for start in ([5.0, 0, 0], [0.0, 0, 5], [-4.0, 1, 9]):
        w = elastic_net(X, y, 0.1, 0.2, np.array(start), 3000)
        assert np.isclose(w[0], w[2]) and w[0] > 1 and w[1] == 0


def test_every_slope_is_balanced_at_the_end():
    X, y = _random()
    w = elastic_net(X, y, 0.3, 0.4, np.zeros(6), 3000)
    pull = X.T @ (y - X @ w) / len(y) - 0.4 * w
    used = w != 0
    assert 0 < used.sum() < 6
    assert np.allclose(pull[used], 0.3 * np.sign(w[used])) and np.all(
        np.abs(pull) <= 0.3 + 1e-9
    )


def test_only_the_absolute_values_give_the_lasso():
    X, y = _random(2)
    assert np.allclose(
        elastic_net(X, y, 0.2, 0.0, np.ones(6), 4000), lasso(X, y, 0.2, 500), atol=1e-7
    )


def test_only_the_squares_give_ridge_regression():
    X, y = _random(3)
    want = np.linalg.solve(X.T @ X / 50 + 0.7 * np.eye(6), X.T @ y / 50)
    assert np.allclose(elastic_net(X, y, 0.0, 0.7, np.zeros(6), 2000), want)


def test_no_round_makes_the_loss_larger():
    X, y = _random(4)
    X[:, 1] = X[:, 0] + 0.01 * X[:, 1]
    start = np.array([5.0, -5, 5, -5, 5, -5])
    losses = [
        _loss(X, y, elastic_net(X, y, 0.2, 0.1, start, n), 0.2, 0.1) for n in range(40)
    ]
    assert all(b <= a + 1e-10 for a, b in zip(losses, losses[1:]))


def test_the_start_stays_as_it_was():
    X, y = _random(5)
    start = np.ones(6)
    copies = X.copy(), y.copy()
    assert np.array_equal(elastic_net(X, y, 0.1, 0.1, start, 0), np.ones(6))
    elastic_net(X, y, 0.1, 0.1, start, 5)
    assert (
        np.array_equal(start, np.ones(6))
        and np.array_equal(X, copies[0])
        and np.array_equal(y, copies[1])
    )
