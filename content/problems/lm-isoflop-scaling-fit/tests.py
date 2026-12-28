import math

import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
valley, power_law = mod.valley, mod.power_law


def test_the_bottom_of_an_exact_bowl():
    N = np.array([1e6, 1e7, 1e8, 1e9])
    got = valley(N, 2 + 0.03 * (np.log(N) - math.log(3e7)) ** 2)
    assert math.isclose(got, 3e7, rel_tol=1e-6) and type(got) is float


def test_the_bottom_lies_between_the_runs():
    # Over ln(N) = 0, 1, 2, 3 the losses are symmetric around 1.5.
    assert math.isclose(
        valley(np.exp([0.0, 1, 2, 3]), np.array([5.0, 1, 1, 5])), math.exp(1.5)
    )


def test_the_bottom_can_lie_outside_of_the_runs():
    N = np.array([1.0, 2.0, 4.0])
    assert math.isclose(valley(N, (np.log(N) - 5) ** 2), math.exp(5), rel_tol=1e-6)


def test_noise_moves_the_bottom_only_a_little():
    rng = np.random.default_rng(0)
    N = np.geomspace(1e6, 1e9, 9)
    got = [
        valley(N, 2 + 0.03 * (np.log(N) - math.log(3e7)) ** 2 + rng.normal(0, 0.01, 9))
        for _ in range(50)
    ]
    assert np.std(np.log(got)) < 0.2 and abs(np.mean(np.log(got)) - math.log(3e7)) < 0.1


def test_losses_without_a_bowl_are_refused():
    N = np.array([1.0, 10.0, 100.0])
    with pytest.raises(ValueError):
        valley(N, np.array([1.0, 2.0, 1.0]))


def test_an_exact_law_is_found_again():
    x = np.array([1e18, 1e19, 1e21])
    a, b = power_law(x, 0.09 * x**0.46)
    assert math.isclose(a, 0.09, rel_tol=1e-6) and math.isclose(b, 0.46, rel_tol=1e-9)
    assert type(a) is float and type(b) is float


def test_a_law_that_falls():
    assert np.allclose(power_law(np.array([1.0, 4.0]), np.array([8.0, 4.0])), (8, -0.5))


def test_the_law_minimizes_the_errors_of_the_logarithms():
    rng = np.random.default_rng(1)
    x = np.geomspace(1, 1e6, 30)
    y = 5 * x**0.7 * np.exp(rng.normal(0, 0.3, 30))
    a, b = power_law(x, y)
    error = lambda a, b: np.sum((np.log(y) - math.log(a) - b * np.log(x)) ** 2)
    assert all(
        error(a, b) <= error(a * k, b + d)
        for k in (0.99, 1, 1.01)
        for d in (-1e-3, 0, 1e-3)
    )
