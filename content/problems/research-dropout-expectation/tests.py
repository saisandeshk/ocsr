import itertools

import numpy as np
from solution import dropout, noise


class Given:
    def __init__(self, numbers):
        self.numbers = np.array(numbers)

    def random(self, shape=None):
        return self.numbers.reshape(shape)


def test_what_stays_is_divided_by_its_probability():
    x = np.array([1.0, 2.0, 3.0, 4.0])
    np.testing.assert_allclose(
        dropout(x, 0.2, Given([0.1, 0.9, 0.5, 0.19])), [0, 2.5, 3.75, 0]
    )


def test_every_entry_of_a_matrix_is_decided_by_itself():
    x = np.ones((2, 3))
    result = dropout(x, 0.5, Given([0.1, 0.6, 0.2, 0.7, 0.3, 0.8]))
    np.testing.assert_allclose(result, [[0, 2, 0], [2, 0, 2]])


def test_without_dropout_nothing_changes():
    x = np.random.default_rng(0).normal(size=(3, 4))
    np.testing.assert_allclose(dropout(x, 0.0, np.random.default_rng(1)), x)
    np.testing.assert_allclose(noise(np.array([0.5, 0.5]), np.ones((2, 3)), 0.0), 0)


def test_the_mean_stays_the_same():
    x = np.array([5.0, -2.0, 0.0])
    rng = np.random.default_rng(0)
    mean = np.mean([dropout(x, 0.3, rng) for _ in range(40_000)], axis=0)
    np.testing.assert_allclose(mean, x, atol=0.05)


def test_the_noise_agrees_with_all_possible_draws():
    p, weights = 0.3, np.array([0.5, 0.2, 0.3])
    values = np.array([[1.0, -2.0], [4.0, 0.0], [-1.0, 3.0]])
    draws, chances = [], []
    for on in itertools.product([0, 1], repeat=3):
        draws.append(weights * on / (1 - p) @ values)
        chances.append(np.prod([1 - p if o else p for o in on]))
    draws, chances = np.array(draws), np.array(chances)
    mean = chances @ draws
    np.testing.assert_allclose(mean, weights @ values)
    np.testing.assert_allclose(
        noise(weights, values, p), np.sqrt(chances @ (draws - mean) ** 2)
    )


def test_the_noise_falls_with_the_root_of_how_many_share_the_weight():
    one, many = (noise(np.full(n, 1 / n), np.ones((n, 1)), 0.5)[0] for n in (1, 100))
    np.testing.assert_allclose([one, many], [1, 0.1])


def test_the_array_is_not_changed():
    x = np.ones(5)
    dropout(x, 0.9, np.random.default_rng(0))
    np.testing.assert_array_equal(x, 1)
