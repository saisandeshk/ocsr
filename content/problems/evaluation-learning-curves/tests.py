import numpy as np

from _load import load_solution

mod = load_solution(__file__)
learning_curve = mod.learning_curve


def mean_model(X, y):
    """Always says the mean of what it has seen."""
    middle = y.mean()
    return lambda Z: np.full(len(Z), middle)


X, Y = np.arange(4.0), np.array([1.0, 3.0, 5.0, 7.0])
X_VAL, Y_VAL = np.zeros(2), np.array([4.0, 4.0])


def test_the_errors_of_a_model_that_says_the_mean():
    # From two rows, it says 2; from four, 4.
    train, val = learning_curve(mean_model, X, Y, X_VAL, Y_VAL, [2, 4])
    assert np.allclose(train, [1, 5]) and np.allclose(val, [4, 0])


def test_the_errors_come_in_the_order_of_the_sizes():
    train, val = learning_curve(mean_model, X, Y, X_VAL, Y_VAL, [4, 1, 2])
    assert np.allclose(train, [5, 0, 1]) and np.allclose(val, [0, 9, 4])


def test_each_model_sees_only_the_first_rows():
    seen = []

    def spy(X, y):
        seen.append((X.copy(), y.copy()))
        return mean_model(X, y)

    learning_curve(spy, X, Y, X_VAL, Y_VAL, [1, 3])
    assert len(seen) == 2
    for n, (a, b) in zip((1, 3), seen):
        assert np.array_equal(a, X[:n]) and np.array_equal(b, Y[:n])


def test_the_validation_error_uses_every_validation_row():
    asked = []

    def spy(X, y):
        return lambda Z: (asked.append(len(Z)), np.zeros(len(Z)))[1]

    _, val = learning_curve(spy, X, Y, np.zeros(7), np.arange(7.0), [2])
    assert sorted(asked) == [2, 7] and np.allclose(val, np.mean(np.arange(7.0) ** 2))


def test_rows_with_several_features_work():
    rng = np.random.default_rng(0)
    A, b = rng.normal(size=(30, 3)), rng.normal(size=30)

    def least_squares(X, y):
        w = np.linalg.lstsq(X, y, rcond=None)[0]
        return lambda Z: Z @ w

    train, val = learning_curve(least_squares, A, b, A[:5], b[:5], [3, 30])
    w = np.linalg.lstsq(A, b, rcond=None)[0]
    assert np.isclose(train[0], 0, atol=1e-18) and np.isclose(
        train[1], np.mean((A @ w - b) ** 2)
    )
    assert np.isclose(val[1], np.mean((A[:5] @ w - b[:5]) ** 2))


def test_a_stiff_and_a_free_model_show_their_shapes():
    rng = np.random.default_rng(1)
    x, z = rng.random(800), rng.random(800)
    a, b = (
        np.sin(6 * x) + rng.normal(0, 0.2, 800),
        np.sin(6 * z) + rng.normal(0, 0.2, 800),
    )
    stiff = learning_curve(mod.polynomial(1), x, a, z, b, [20, 800])
    free = learning_curve(mod.polynomial(9), x, a, z, b, [20, 800])
    assert stiff[1][1] > 0.15 and abs(stiff[1][1] - stiff[0][1]) < 0.03
    assert free[1][0] - free[0][0] > 2 * (free[1][1] - free[0][1]) and free[1][1] < 0.06
