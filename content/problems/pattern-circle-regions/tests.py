import math
import random
from itertools import combinations

from _load import load_solution

mod = load_solution(__file__)
cross, regions, first_break = mod.cross, mod.regions, mod.first_break


def all_lines(n):
    return list(combinations(range(n), 2))


def side(p, q, r):
    """On which side of the line from p to q the point r lies."""
    return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0]) > 0


def cross_on_paper(a, b, n):
    """The same question, asked of real points on a real circle."""
    at = [
        (math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n)) for i in range(n)
    ]
    (p, q), (r, s) = [(at[i], at[j]) for i, j in (a, b)]
    return side(p, q, r) != side(p, q, s) and side(r, s, p) != side(r, s, q)


def test_no_line_and_one_line():
    assert regions([]) == 1 and regions([(0, 1)]) == 2


def test_two_lines_that_cross_and_two_that_do_not():
    assert cross((0, 2), (1, 3)) and cross((1, 3), (0, 2))
    assert not cross((0, 1), (2, 3)) and not cross((0, 3), (1, 2))
    assert regions([(0, 2), (1, 3)]) == 4 and regions([(0, 3), (1, 2)]) == 3


def test_the_order_of_the_ends_makes_no_difference():
    for a in ((0, 3), (3, 0)):
        assert cross(a, (1, 5)) and cross(a, (5, 1))
        assert not cross(a, (4, 5)) and not cross(a, (2, 1))


def test_lines_with_a_common_end_do_not_cross():
    assert not any(cross((2, 5), b) for b in ((2, 3), (4, 5), (0, 2), (5, 7), (3, 2)))


def test_crossing_agrees_with_a_drawing():
    lines = all_lines(9)
    for a in lines:
        for b in lines:
            if not set(a) & set(b):
                assert cross(a, b) == cross_on_paper(a, b, 9), (a, b)


def test_all_lines_follow_the_formula():
    for n in range(1, 15):
        want = 1 + math.comb(n, 2) + math.comb(n, 4)
        assert regions(all_lines(n)) == want


def test_some_of_the_lines_agree_with_eulers_formula():
    # Regions inside = edges - corners + 1, for a drawing that hangs together.
    rng = random.Random(3)
    for _ in range(30):
        lines = rng.sample(all_lines(10), rng.randint(1, 20))
        lines = [line[::-1] if rng.random() < 0.5 else line for line in lines]
        crossings = sum(
            cross_on_paper(a, b, 10)
            for a, b in combinations(lines, 2)
            if not set(a) & set(b)
        )
        corners = 10 + crossings
        edges = 10 + len(lines) + 2 * crossings
        assert regions(lines) == edges - corners + 1


def test_the_first_number_at_which_a_guess_breaks():
    double = lambda n: 2 ** (n - 1)
    truth = lambda n: 1 + math.comb(n, 2) + math.comb(n, 4)
    assert first_break(double, truth, 100) == 6
    assert first_break(double, truth, 6) == 6 and first_break(double, truth, 5) is None
    assert first_break(lambda n: 0, lambda n: 1, 3) == 1


def test_a_famous_formula_for_primes_breaks_late():
    prime = lambda n: n > 1 and all(n % d for d in range(2, math.isqrt(n) + 1))
    assert first_break(lambda n: True, lambda n: prime(n * n - n + 41), 1000) == 41
