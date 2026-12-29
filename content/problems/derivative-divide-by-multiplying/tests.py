import math
import random
import time
from fractions import Fraction

from _load import load_solution

mod = load_solution(__file__)
newton, reciprocal, quotient = mod.newton, mod.reciprocal, mod.quotient


class Whole(int):
    """A whole number that refuses to be divided."""

    def _no(self, *_):
        raise AssertionError("no division, please")

    __floordiv__ = __rfloordiv__ = __truediv__ = __rtruediv__ = _no
    __mod__ = __rmod__ = __divmod__ = __rdivmod__ = _no


for name in (
    "add",
    "radd",
    "sub",
    "rsub",
    "mul",
    "rmul",
    "lshift",
    "rlshift",
    "rshift",
    "rrshift",
    "neg",
    "abs",
    "and",
    "or",
    "xor",
):

    def keep(self, *others, _plain=getattr(int, f"__{name}__")):
        return Whole(_plain(self, *others))

    setattr(Whole, f"__{name}__", keep)


def test_newton_finds_roots_and_angles():
    points = newton(lambda x: x**3 - 5, lambda x: 3 * x * x, 2.0, 7)
    assert len(points) == 8 and points[0] == 2.0
    assert math.isclose(points[-1] ** 3, 5, rel_tol=1e-15)
    assert math.isclose(newton(math.sin, math.cos, 3.0, 4)[-1], math.pi, rel_tol=1e-15)


def test_newton_with_fractions_is_exact():
    points = newton(lambda x: x * x - 2, lambda x: 2 * x, Fraction(1), 3)
    assert points == [1, Fraction(3, 2), Fraction(17, 12), Fraction(577, 408)]


def test_the_missing_part_is_squared():
    rng = random.Random(0)
    for _ in range(30):
        a = Fraction(rng.randint(1, 50), rng.randint(1, 50))
        x = Fraction(rng.randint(1, 99), 50) / a
        points = reciprocal(a, x, 5)
        assert len(points) == 6 and points[0] == x
        for k, y in enumerate(points):
            assert 1 - a * y == (1 - a * x) ** (2**k)


def test_a_reciprocal_with_floats():
    assert math.isclose(reciprocal(3.7, 0.2, 7)[-1], 1 / 3.7, rel_tol=1e-15)
    assert math.isclose(reciprocal(-0.4, -2.0, 7)[-1], -2.5, rel_tol=1e-15)
    # Outside of the range the points run away.
    assert abs(reciprocal(1.0, 2.5, 6)[-1]) > 1e10


def test_all_small_quotients():
    for n in range(1, 80):
        for d in range(1, 90):
            q = 0
            while (q + 1) * d <= n:
                q += 1
            assert quotient(Whole(n), Whole(d)) == q, (n, d)


def test_large_quotients_without_division():
    rng = random.Random(1)
    for _ in range(200):
        n = rng.randrange(1, 10 ** rng.randint(1, 300))
        d = rng.randrange(1, 10 ** rng.randint(1, 300))
        q = quotient(Whole(n), Whole(d))
        assert 0 <= n - int(q) * d < d
    for n, d in (
        (10**50, 10**25),
        (10**50 - 1, 10**25),
        (2**200, 2**100 - 1),
        (2**200 - 1, 1),
    ):
        assert 0 <= n - int(quotient(Whole(n), Whole(d))) * d < d


def test_ten_thousand_digits_in_time():
    rng = random.Random(2)
    n, d = rng.randrange(10**9999, 10**10000), rng.randrange(10**4999, 10**5000)
    start = time.thread_time()
    q = quotient(Whole(n), Whole(d))
    assert time.thread_time() - start < 1
    assert 0 <= n - int(q) * d < d
