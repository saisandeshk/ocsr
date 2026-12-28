import time

import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
walk, worth = mod.walk, mod.worth


class Fixed:
    """Gives the numbers that it was told to give."""

    def __init__(self, normal, uniform):
        self.n, self.u = iter(normal), iter(uniform)

    def normal(self):
        return next(self.n)

    def random(self):
        return next(self.u)


def bell(x):
    return -(x**2) / 2


def test_uphill_is_always_accepted_and_downhill_sometimes():
    # From 2 to 1: uphill. From 1 to 3: ratio e^-4 = 0.018.
    # From 1 to 2: ratio e^-1.5 = 0.22.
    rng = Fixed([-1, 2, 1, 1], [0.999, 0.019, 0.23, 0.22])
    places, accepted = walk(bell, 2.0, 4, 1.0, rng)
    assert places.tolist() == [1, 1, 1, 2] and accepted == 0.5


def test_the_width_stretches_the_steps():
    places, _ = walk(lambda x: 0.0, 0.0, 3, 2.5, Fixed([1, -2, 0.4], [0.5] * 3))
    assert places == pytest.approx([2.5, -2.5, -1.5])


def test_impossible_places_are_never_entered():
    places, _ = walk(
        lambda x: 0.0 if 0 < x < 1 else -np.inf,
        0.5,
        20_000,
        0.6,
        np.random.default_rng(1),
    )
    assert (
        places.min() > 0
        and places.max() < 1
        and np.histogram(places, 4, (0, 1))[0] / 20_000
        == pytest.approx([0.25] * 4, abs=0.03)
    )


def test_the_walk_has_the_right_mean_and_spread():
    places, accepted = walk(
        lambda x: 7 - (x - 3) ** 2 / 8, 3.0, 40_000, 5.0, np.random.default_rng(2)
    )
    assert (
        places.mean() == pytest.approx(3, abs=0.12)
        and places.std() == pytest.approx(2, abs=0.1)
        and 0.3 < accepted < 0.6
    )


def test_a_constant_changes_nothing():
    a, _ = walk(bell, 0.0, 500, 1.0, np.random.default_rng(3))
    b, _ = walk(lambda x: bell(x) + 1234, 0.0, 500, 1.0, np.random.default_rng(3))
    assert np.allclose(a, b)


def test_independent_values_are_worth_themselves():
    x = np.random.default_rng(4).normal(size=5000)
    assert worth(x) == pytest.approx(5000, rel=0.1)
    # The first correlation is negative, so nothing is added.
    assert worth(np.array([1.0, -1.0, 1.0, -1.0])) == 4


def test_repeated_values_are_worth_less():
    x = np.random.default_rng(5).normal(size=4000)
    assert worth(np.repeat(x, 5)) == pytest.approx(4000, rel=0.15)
    # By hand: c is -1.5, -0.5, 0.5, 1.5, and the first correlation is 1.25 / 5.
    # The second is negative.
    assert worth(np.array([1.0, 2.0, 3.0, 4.0])) == pytest.approx(4 / 1.5)


def test_a_long_walk_is_judged_quickly():
    x = np.random.default_rng(6).normal(size=20_000)
    start = time.thread_time()
    worth(np.convolve(x, np.ones(30), "same"))
    assert time.thread_time() - start < 1
