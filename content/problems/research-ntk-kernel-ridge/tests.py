import numpy as np

from _load import load_solution

_module = load_solution(__file__)
predict = _module.predict
left_out_errors = _module.left_out_errors


def some(N, seed=0):
    rng = np.random.default_rng(seed)
    x = rng.uniform(-3, 3, size=N)
    return np.exp(-((x[:, None] - x) ** 2)), np.cos(x) + 0.1 * rng.normal(size=N)


def one_by_one(K, y, lam):
    errors = []
    for i in range(len(y)):
        rest = np.arange(len(y)) != i
        a = np.linalg.solve(K[np.ix_(rest, rest)] + lam * np.eye(len(y) - 1), y[rest])
        errors.append(y[i] - K[i, rest] @ a)
    return np.array(errors)


def test_one_example_by_hand():
    # a = 6 / (2 + 1) = 2
    got = predict(
        np.array([[2.0]]), np.array([6.0]), np.array([[2.0], [0.5], [0.0]]), lam=1.0
    )
    assert got.shape == (3,) and np.allclose(got, [4, 1, 0])


def test_two_examples_by_hand():
    # Without the second one, a = 4 / (1 + 1) = 2,
    # and the prediction for the second one is 0.5 * 2.
    K, y = np.array([[1.0, 0.5], [0.5, 1.0]]), np.array([4.0, 8.0])
    assert np.allclose(left_out_errors(K, y, lam=1.0), [4 - 0.5 * 4, 8 - 0.5 * 2])


def test_a_tiny_lambda_runs_through_every_point():
    K, y = np.array([[1.0, 0.2], [0.2, 1.0]]), np.array([3.0, -1.0])
    assert np.allclose(predict(K, y, K, 1e-10), y)


def test_a_huge_lambda_predicts_nothing():
    K, y = some(8)
    assert np.allclose(predict(K, y, K, 1e9), 0, atol=1e-6) and np.allclose(
        left_out_errors(K, y, 1e9), y, atol=1e-6
    )


def test_agrees_with_leaving_out_each_example():
    for N, lam in ((2, 1.0), (7, 0.1), (30, 0.01), (30, 5.0)):
        K, y = some(N, seed=N)
        got = left_out_errors(K, y, lam)
        assert got.shape == (N,) and np.allclose(
            got, one_by_one(K, y, lam), rtol=1e-6
        ), (N, lam)


def test_the_honest_error_is_larger_than_the_one_on_seen_points():
    K, y = some(25, seed=1)
    for lam in (0.01, 1.0):
        assert (
            np.abs(left_out_errors(K, y, lam)) > np.abs(y - predict(K, y, K, lam))
        ).all(), lam


def test_two_equal_examples_are_allowed():
    K, y = np.ones((2, 2)), np.array([1.0, 3.0])
    # Both get the same weight: the sum of the two is 4 / (2 + 2).
    assert np.allclose(predict(K, y, K, 2.0), [1, 1])


def test_many_examples_with_a_single_fit():
    K, y = some(1200, seed=2)
    got = left_out_errors(K, y, 0.5)
    rest = np.arange(1200) != 700
    a = np.linalg.solve(K[np.ix_(rest, rest)] + 0.5 * np.eye(1199), y[rest])
    assert np.isclose(got[700], y[700] - K[700, rest] @ a, rtol=1e-6)


def test_nothing_is_changed():
    K, y = np.array([[1.0, 0.5], [0.5, 1.0]]), np.array([4.0, 8.0])
    predict(K, y, K, 1.0)
    left_out_errors(K, y, 1.0)
    assert K.tolist() == [[1, 0.5], [0.5, 1]] and y.tolist() == [4, 8]
