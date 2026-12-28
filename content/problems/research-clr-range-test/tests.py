import math

import numpy as np

from _load import load_solution

range_test = load_solution(__file__).range_test


class Script:
    """A step that says the losses of a list, and notes the rates."""

    def __init__(self, losses):
        self.losses, self.rates = losses, []

    def __call__(self, lr):
        self.rates.append(lr)
        return float(self.losses[len(self.rates) - 1])


def test_the_rates_grow_by_the_same_factor():
    script = Script([1.0] * 5)
    _, tried = range_test(script, 1e-4, 1.0, 5)
    assert np.allclose(tried, [1e-4, 1e-3, 1e-2, 1e-1, 1]) and np.allclose(
        script.rates, tried
    )


def test_a_tenth_of_the_lowest_point_is_taken():
    best, _ = range_test(Script([10, 9, 4, 5, 6]), 1.0, 16.0, 5, smooth=0.0)
    assert math.isclose(best, 0.4)


def test_the_loss_is_smoothed_first():
    # Smoothed with 0.5: 8, 5, 4.5, 4.75, 5.4.
    # The lowest raw loss comes one step earlier.
    best, _ = range_test(Script([8, 2, 4, 5, 6]), 1.0, 16.0, 5, smooth=0.5)
    assert math.isclose(best, 0.4)


def test_an_explosion_ends_the_test():
    script = Script([10, 5, 2, 9, 1])
    best, tried = range_test(script, 1.0, 16.0, 5, smooth=0.0)
    assert (
        len(script.rates) == 4
        and np.allclose(tried, [1, 2, 4])
        and math.isclose(best, 0.4)
    )


def test_four_times_the_lowest_is_still_allowed():
    _, tried = range_test(Script([10, 2, 8, 1, 4]), 1.0, 16.0, 5, smooth=0.0)
    assert len(tried) == 5


def test_a_loss_that_is_not_a_number_ends_the_test():
    for bad in (math.nan, math.inf):
        script = Script([3, 2, 1, bad, 0])
        best, tried = range_test(script, 1.0, 16.0, 5)
        assert (
            len(tried) == 3
            and len(script.rates) == 4
            and math.isclose(best, tried[-1] / 10)
        )


def test_of_two_lowest_points_the_smaller_rate_counts():
    best, _ = range_test(Script([5, 2, 3, 2]), 1.0, 8.0, 4, smooth=0.0)
    assert math.isclose(best, 0.2)


def test_it_finds_a_rate_that_works():
    rng = np.random.default_rng(0)
    A = rng.normal(size=(400, 8))
    target = rng.normal(size=8)

    def train(w, lr):
        rows = rng.integers(400, size=16)
        error = A[rows] @ (w - target)
        w -= lr * 2 * A[rows].T @ error / 16
        return float(np.mean(error**2))

    w = np.zeros(8)
    best, tried = range_test(lambda lr: train(w, lr), 1e-6, 100, 120)
    assert 3e-3 < best < tried[-1] / 10 and tried[-1] < 3
    w = np.zeros(8)
    assert [train(w, best) for _ in range(800)][-1] < 0.01
