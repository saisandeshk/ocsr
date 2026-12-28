import numpy as np

from _load import load_solution

ridge_regression_closed_form = load_solution(__file__).ridge_regression_closed_form


def some(N, D, seed=0):
    rng = np.random.default_rng(seed)
    X = rng.normal(size=(N, D))
    return X, X @ np.arange(1.0, D + 1) + 2 + rng.normal(scale=0.5, size=N)


def cost(X, y, w, b, alpha):
    return np.sum((X @ w + b - y) ** 2) + alpha * np.sum(w**2)


def test_one_feature_by_hand():
    # Around their means, x is -1, 0, 1 and y is -2, 0, 2.
    # The weight is 4 / (2 + alpha).
    x, y = np.array([[0.0], [1.0], [2.0]]), np.array([5.0, 7.0, 9.0])
    for alpha, w in ((0.0, 2.0), (2.0, 1.0), (6.0, 0.5)):
        weight, bias = ridge_regression_closed_form(x, y, alpha)
        assert np.allclose(weight, [[w]]) and np.allclose(bias, [7.0 - w])


def test_the_result_has_the_shapes_of_a_linear_layer():
    weight, bias = ridge_regression_closed_form(*some(20, 4))
    assert weight.shape == (1, 4) and bias.shape == (1,)


def test_a_price_of_0_is_the_plain_line():
    X, y = some(30, 3)
    weight, bias = ridge_regression_closed_form(X, y, alpha=0.0)
    want = np.linalg.lstsq(np.column_stack([X, np.ones(30)]), y, rcond=None)[0]
    assert np.allclose(weight[0], want[:3]) and np.allclose(bias, want[3:])


def test_no_other_answer_costs_less():
    X, y = some(25, 3, seed=1)
    weight, bias = ridge_regression_closed_form(X, y, alpha=4.0)
    rng, best = np.random.default_rng(0), cost(X, y, weight[0], bias[0], 4.0)
    for _ in range(100):
        w, b = weight[0] + rng.normal(size=3) * 0.02, bias[0] + rng.normal() * 0.02
        assert cost(X, y, w, b, 4.0) > best


def test_the_bias_is_free():
    X, y = some(40, 2, seed=2)
    weight, bias = ridge_regression_closed_form(X, y, alpha=30.0)
    lifted_weight, lifted_bias = ridge_regression_closed_form(X, y + 1000, alpha=30.0)
    assert np.allclose(weight, lifted_weight) and np.allclose(lifted_bias - bias, 1000)


def test_a_higher_price_makes_the_weights_shorter():
    X, y = some(30, 4, seed=3)
    lengths = [
        np.linalg.norm(ridge_regression_closed_form(X, y, a)[0])
        for a in (0.0, 1.0, 10.0, 100.0, 1e6)
    ]
    assert lengths == sorted(lengths, reverse=True) and lengths[-1] < 1e-3


def test_with_an_endless_price_the_mean_is_left():
    X, y = some(30, 2, seed=4)
    _, bias = ridge_regression_closed_form(X, y, alpha=1e12)
    assert np.allclose(bias, y.mean())


def test_two_equal_features_share_the_weight():
    x = np.arange(5.0)[:, None]
    weight, _ = ridge_regression_closed_form(np.hstack([x, x]), 4 * x[:, 0], alpha=1e-6)
    assert np.allclose(weight, [[2.0, 2.0]], atol=1e-3)


def test_fewer_examples_than_weights():
    X, y = some(3, 8, seed=5)
    weight, bias = ridge_regression_closed_form(X, y, alpha=0.5)
    # At the best point the errors and the price are in balance for each feature.
    assert np.allclose(X.T @ (y - X @ weight[0] - bias[0]), 0.5 * weight[0])


def test_the_data_are_left_as_they_were():
    X, y = some(6, 2)
    X2, y2 = X.copy(), y.copy()
    ridge_regression_closed_form(X2, y2, alpha=1.0)
    assert np.array_equal(X, X2) and np.array_equal(y, y2)
