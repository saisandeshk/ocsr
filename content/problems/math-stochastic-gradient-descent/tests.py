import numpy as np

from _load import load_solution

_module = load_solution(__file__)
one_by_one = _module.one_by_one
mean_so_far = _module.mean_so_far


def test_two_steps_by_hand():
    X, y = np.array([[1.0, 2.0], [3.0, 0.0]]), np.array([4.0, 1.0])
    # First: error -4, so w = 0.1 * 4 * (1, 2).
    # Then: error 1.2 - 1, so w loses 0.1 * 0.2 * (3, 0).
    got = one_by_one(X, y, lambda n: 0.1)
    assert np.allclose(got, [[0.4, 0.8], [0.34, 0.8]])


def test_the_rate_gets_the_number_of_the_example():
    seen = []

    def rate(n):
        seen.append(n)
        return 1 / n

    got = one_by_one(np.ones((3, 1)), np.array([1.0, 1.0, 4.0]), rate)
    assert set(seen) == {1, 2, 3} and np.allclose(got, [[1], [1], [2]])


def test_a_row_for_each_example():
    X = np.random.default_rng(0).normal(size=(9, 4))
    assert one_by_one(X, X[:, 0], lambda n: 0.01).shape == (9, 4)


def test_an_example_that_fits_moves_nothing():
    X, y = np.array([[2.0], [5.0], [7.0]]), np.array([6.0, 15.0, 21.0])
    # The first step goes right to w = 3, and the others fit already.
    assert np.allclose(one_by_one(X, y, lambda n: 0.25), [[3], [3], [3]])


def test_the_mean_after_each_value():
    values = np.random.default_rng(1).normal(size=50)
    want = [values[: n + 1].mean() for n in range(50)]
    got = mean_so_far(values)
    assert got.shape == (50,) and np.allclose(got, want)


def test_without_noise_the_true_weights_are_found():
    rng, w = np.random.default_rng(2), np.array([1.0, -2.0, 0.5])
    X = rng.normal(size=(2000, 3))
    assert np.allclose(one_by_one(X, X @ w, lambda n: 0.05)[-1], w, atol=1e-6)


def test_a_falling_rate_comes_to_rest():
    rng = np.random.default_rng(3)
    X = np.column_stack([np.ones(8000), rng.uniform(-1, 1, size=8000)])
    y = X @ [1, 2] + rng.normal(size=8000)
    off = lambda rate: np.abs(one_by_one(X, y, rate)[-1000:] - [1, 2]).mean()
    assert off(lambda n: 3 / (n + 30)) < 0.3 * off(lambda n: 0.1)


def test_the_data_stay_as_they_were():
    X, y = np.array([[1.0, 2.0]]), np.array([3.0])
    one_by_one(X, y, lambda n: 0.5)
    mean_so_far(y)
    assert X.tolist() == [[1, 2]] and y.tolist() == [3]
