import numpy as np

from _load import load_solution

mod = load_solution(__file__)
importance, rounded, best_power = mod.importance, mod.rounded, mod.best_power


def some(large=50.0, seed=0):
    rng = np.random.default_rng(seed)
    X, W = rng.normal(size=(300, 40)), rng.normal(size=(9, 40))
    X[:, [3, 17]] *= large
    return W, X


def test_the_importance_ignores_the_sign():
    assert np.allclose(importance(np.array([[1.0, -4.0], [-3.0, 0.0]])), [2, 2])


def test_without_protection_it_is_plain_rounding():
    W = np.array([[7.0, 2.4, -0.6], [0.7, 0.24, -0.06], [2.4, -0.6, -7.0]])
    want = [[7, 2, -1], [0.7, 0.2, -0.1], [2, -1, -7]]
    assert np.allclose(rounded(W, np.ones(3)), want)


def test_a_protected_column_is_rounded_more_finely():
    W = np.array([[7.0, 0.3]])
    # Ten times 0.3 is 3, which is a step. Divided again, it comes back exactly.
    assert np.allclose(rounded(W, np.array([1.0, 10.0])), [[7, 0.3]]) and np.allclose(
        rounded(W, np.ones(2)), [[7, 0]]
    )


def test_a_column_that_is_blown_up_costs_the_others():
    W = np.array([[1.0, 0.4, -0.2]])
    got = rounded(W, np.array([100.0, 1.0, 1.0]))
    assert np.allclose(got, [[1, 0, 0]])


def test_each_row_has_its_own_scale():
    W, _ = some()
    s = np.random.default_rng(1).uniform(0.5, 3, 40)
    whole = rounded(W, s)
    assert whole.shape == W.shape and np.allclose(whole[4:5], rounded(W[4:5], s))


def test_more_levels_bring_the_weights_back():
    W, X = some()
    assert np.allclose(rounded(W, importance(X) ** 0.5, levels=10**7), W, atol=1e-5)


def test_the_best_power_has_the_smallest_error():
    powers = [0, 0.1, 0.25, 0.5, 0.75, 1]
    for seed in range(4):
        W, X = some(seed=seed)
        errors = [
            np.mean((X @ rounded(W, importance(X) ** p).T - X @ W.T) ** 2)
            for p in powers
        ]
        assert best_power(W, X, powers) == powers[int(np.argmin(errors))]


def test_protection_pays_for_a_few_large_inputs():
    W, X = some()
    error = lambda p: np.mean((X @ (rounded(W, importance(X) ** p) - W).T) ** 2)
    p = best_power(W, X, [0, 0.1, 0.2, 0.3, 0.4, 0.5, 1])
    assert 0 < p < 1 and error(p) < 0.5 * error(0) and error(p) < error(1)


def test_nothing_that_was_passed_in_is_changed():
    W, X = some()
    a, b = W.copy(), X.copy()
    best_power(W, X, [0, 0.5])
    assert np.array_equal(W, a) and np.array_equal(X, b)
