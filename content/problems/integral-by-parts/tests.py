import math
import random
from fractions import Fraction

from _load import load_solution

mod = load_solution(__file__)
times_exp, times_sine = mod.times_exp, mod.times_sine
area_to_infinity = mod.area_to_infinity

F = Fraction


def slope(p):
    return [k * p[k] for k in range(1, len(p))] + [0]


def random_polynomial(rng):
    return [F(rng.randint(-9, 9), rng.randint(1, 4)) for _ in range(rng.randint(1, 8))]


def random_factor(rng):
    return F(rng.choice((-1, 1)) * rng.randint(1, 9), rng.randint(1, 4))


def value(p, x):
    return sum(float(c) * x**k for k, c in enumerate(p))


def area(f, a, b, n=2000):
    h = (b - a) / n
    odd = sum(f(a + (2 * i + 1) * h) for i in range(n // 2))
    even = sum(f(a + 2 * i * h) for i in range(1, n // 2))
    return h / 3 * (f(a) + f(b) + 4 * odd + 2 * even)


def test_a_square_times_exp_by_hand():
    assert list(times_exp([0, 0, 1], 1)) == [2, -2, 1]
    assert list(times_exp([3], 2)) == [F(3, 2)]


def test_the_derivative_gives_the_integrand_back():
    rng = random.Random(0)
    for _ in range(100):
        p, a = random_polynomial(rng), random_factor(rng)
        q = times_exp(p, a)
        assert len(q) == len(p)
        assert [d + a * c for d, c in zip(slope(q), q)] == p
        assert all(isinstance(c, (int, Fraction)) for c in q)


def test_x_times_sine_by_hand():
    u, v = times_sine([0, 1], 1)
    assert (list(u), list(v)) == ([0, -1], [1, 0])


def test_the_derivative_gives_the_sine_back():
    rng = random.Random(1)
    for _ in range(100):
        p, w = random_polynomial(rng), random_factor(rng)
        u, v = times_sine(p, w)
        assert len(u) == len(v) == len(p)
        # Next to the cosine there is nothing, and next to the sine there is p.
        assert all(d + w * c == 0 for d, c in zip(slope(u), v))
        assert [d - w * c for d, c in zip(slope(v), u)] == p


def test_areas_agree_with_adding_up_slices():
    p = [1, -2, 0, F(1, 2)]
    q = times_exp(p, F(-3, 2))
    exact = value(q, 2) * math.exp(-3) - value(q, 0)
    assert math.isclose(exact, area(lambda x: value(p, x) * math.exp(-1.5 * x), 0, 2),
                        rel_tol=1e-9)
    u, v = times_sine(p, 3)
    exact = value(u, 2) * math.cos(6) + value(v, 2) * math.sin(6) - value(u, 0)
    assert math.isclose(exact, area(lambda x: value(p, x) * math.sin(3 * x), 0, 2),
                        rel_tol=1e-9)


def test_the_areas_of_the_powers_are_factorials():
    for n in range(51):
        assert area_to_infinity([0] * n + [1]) == math.factorial(n)


def test_the_area_of_a_mixed_polynomial():
    assert area_to_infinity([5]) == 5
    assert area_to_infinity([1, F(1, 2), 0, -1]) == 1 + F(1, 2) - 6


def test_a_high_degree_stays_exact():
    p = [0] * 50 + [1]
    q = times_exp(p, 7)
    assert q[50] == F(1, 7) and q[0] == F(math.factorial(50), 7**51)
