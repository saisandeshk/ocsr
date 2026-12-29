import random
from fractions import Fraction
from math import inf

from _load import load_solution

mod = load_solution(__file__)
leading, limit = mod.leading, mod.limit

F = Fraction


def times(p, q):
    out = [0] * (len(p) + len(q) - 1)
    for i, a in enumerate(p):
        for j, b in enumerate(q):
            out[i + j] += a * b
    return out


def with_factor(p, a, m):
    """p(x) * (x - a)**m, multiplied out."""
    for _ in range(m):
        p = times(p, [-a, 1])
    return p


def value(p, x):
    return sum(c * x**k for k, c in enumerate(p))


def random_rest(rng, a):
    """A polynomial that is not 0 at a."""
    while True:
        p = [F(rng.randint(-9, 9), rng.randint(1, 3)) for _ in range(rng.randint(1, 5))]
        if value(p, a) != 0:
            return p


def test_a_polynomial_that_is_not_zero_there():
    assert tuple(leading([1, 2, 3], 2)) == (0, 17) and tuple(leading([5], 9)) == (0, 5)


def test_a_factor_that_appears_twice():
    assert tuple(leading([2, -3, 0, 1], 1)) == (2, 3)
    assert tuple(leading([0, 0, 0, -4], 0)) == (3, -4)
    assert tuple(leading([0, 1, 0, 0], 0)) == (1, 1)


def test_random_factors_are_counted():
    rng = random.Random(0)
    for _ in range(150):
        a, m = F(rng.randint(-6, 6), rng.randint(1, 4)), rng.randint(0, 6)
        rest = random_rest(rng, a)
        assert tuple(leading(with_factor(rest, a, m), a)) == (m, value(rest, a))


def test_an_ordinary_quotient():
    assert limit([1, 1], [3, 1], 2) == F(3, 5) and limit([0, 1], [3, 1], 0) == 0
    assert isinstance(limit([1, 1], [3, 1], 2), (int, Fraction))


def test_zero_divided_by_zero():
    assert limit([2, -3, 0, 1], [1, -1, -1, 1], 1) == F(3, 2)
    assert limit([-1] + [0] * 29 + [1], [-1, 1], 1) == 30


def test_all_cases_agree_with_values_near_the_point():
    rng = random.Random(1)
    kinds = set()
    for _ in range(200):
        a, m, n = rng.randint(-3, 3), rng.randint(0, 3), rng.randint(0, 3)
        p, q = (
            with_factor(random_rest(rng, a), a, m),
            with_factor(random_rest(rng, a), a, n),
        )
        h = F(1, 10**9)
        # Exact values on both sides, very close to the point.
        right, left = (
            value(p, a + h) / value(q, a + h),
            value(p, a - h) / value(q, a - h),
        )
        found = limit(p, q, a)
        if found is None:
            assert right * left < 0 and abs(right) > 10**5
        elif found == inf:
            assert min(right, left) > 10**5
        elif found == -inf:
            assert max(right, left) < -(10**5)
        else:
            assert abs(right - found) < 1e-4 and abs(left - found) < 1e-4
        kinds.add(str(found) if found in (None, inf, -inf) else "number")
    assert len(kinds) == 4


def test_nothing_on_top():
    assert limit([0], [0, 1], 0) == 0 and limit([0, 0, 0], [0, 0, 1], 0) == 0


def test_zeros_at_the_end_of_the_list():
    assert limit([-1, 1, 0, 0], [-1, 0, 1, 0], 1) == F(1, 2)
