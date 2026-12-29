import math
import random
from fractions import Fraction

from _load import load_solution

mod = load_solution(__file__)
shift, delta, refute = mod.shift, mod.delta, mod.refute

F = Fraction


def value(coefficients, x):
    return sum(c * x**k for k, c in enumerate(coefficients))


def random_polynomial(rng):
    return [
        F(rng.randint(-20, 20), rng.randint(1, 5)) for _ in range(rng.randint(1, 7))
    ]


def defeated(coefficients, a, epsilon, d):
    """An x within the distance d for which the promise is broken, or None."""
    goal = value(coefficients, a)
    for k in range(-40, 41):
        x = a + d * F(k, 40)
        if k and abs(value(coefficients, x) - goal) > epsilon:
            return x


def test_a_square_shifted_by_hand():
    assert list(shift([0, 0, 1], 3)) == [9, 6, 1]
    assert list(shift([5], 7)) == [5] and list(shift([1, 1], -1)) == [0, 1]


def test_the_shifted_polynomial_has_the_same_values():
    rng = random.Random(0)
    for _ in range(100):
        c, a = random_polynomial(rng), F(rng.randint(-9, 9), rng.randint(1, 4))
        b = shift(c, a)
        assert len(b) == len(c)
        for h in range(-4, 5):
            assert value(b, h) == value(c, a + h)


def test_the_answer_is_positive_and_exact():
    for epsilon in (F(1, 10**30), F(1, 7), 1, 10**12):
        d = delta([1, -4, 0, 2], F(1, 3), epsilon)
        assert d > 0 and isinstance(d, (int, Fraction))


def test_a_line_and_a_constant():
    for epsilon in (F(1, 100), 5, 10**6):
        assert defeated([2, 1000], 5, epsilon, delta([2, 1000], 5, epsilon)) is None
        assert delta([3], 0, epsilon) > 0 and delta([3, 0, 0], 2, epsilon) > 0


def test_no_opponent_defeats_the_answer():
    rng = random.Random(1)
    for _ in range(150):
        c, a = random_polynomial(rng), F(rng.randint(-50, 50), rng.randint(1, 4))
        epsilon = F(rng.randint(1, 9)) * F(10) ** rng.randint(-12, 9)
        x = defeated(c, a, epsilon, delta(c, a, epsilon))
        assert x is None, f"f = {c}, a = {a}, epsilon = {epsilon}: look at x = {x}"


def test_a_large_epsilon_is_no_excuse():
    # Far from a the high powers take over.
    c = [0, 0, 0, 0, 0, 1]
    for epsilon in (1, 1000, 10**6):
        assert defeated(c, 0, epsilon, delta(c, 0, epsilon)) is None


def test_the_opponent_wins_against_every_limit():
    for limit in (0, 0.5, -0.5, 1, -1, 0.3, 7.0, -100.0):
        for d in (1000.0, 1.0, 0.01, 3e-5, 1e-6):
            x = refute(limit, d)
            assert 0 < x <= d
            assert abs(math.sin(1 / x) - limit) >= 0.5 - 1e-9, (limit, d)
