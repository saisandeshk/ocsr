import ast
import math
import time
from pathlib import Path

from _load import load_solution

mod = load_solution(__file__)
pi_between = mod.pi_between


def pi_digits(digits):
    """pi * 10**digits, rounded down, from the formula of Machin."""
    one = 10 ** (digits + 20)

    def arctan_of_one_over(x):
        total = term = one // x
        n, sign = 3, -1
        while term:
            term //= x * x
            total += sign * (term // n)
            n, sign = n + 2, -sign
        return total

    return 4 * (4 * arctan_of_one_over(5) - arctan_of_one_over(239)) // 10**20


def widest(k, d):
    return 10**d // (2 * 4**k) + 20


def test_the_hexagon_by_hand():
    # The inner one has the length 3, the outer one 2 * sqrt(3) = 3.4641016151...
    low, high = pi_between(0, 6)
    assert 2999990 <= low <= 3000000 and 3464101 < high <= 3464110


def test_the_result_of_archimedes():
    low, high = pi_between(4, 8)
    assert low * 71 >= 223 * 10**8 and high * 7 <= 22 * 10**8
    # The polygons themselves: 96 * sin(pi / 96) and 96 * tan(pi / 96).
    assert low == int(96 * math.sin(math.pi / 96) * 10**8) or low < math.pi * 10**8
    assert abs(low / 10**8 - 96 * math.sin(math.pi / 96)) < 1e-6
    assert abs(high / 10**8 - 96 * math.tan(math.pi / 96)) < 1e-6


def test_pi_lies_between_for_every_small_case():
    for d in (1, 2, 3, 5, 9, 14, 40):
        pi = pi_digits(d)
        for k in range(0, 70):
            low, high = pi_between(k, d)
            assert low <= pi < pi + 1 <= high, (k, d)


def test_the_two_numbers_are_close():
    for d in (1, 5, 20, 60):
        for k in (0, 1, 2, 7, 33, 100):
            low, high = pi_between(k, d)
            assert high - low <= widest(k, d), (k, d)


def test_too_many_doublings_do_no_harm():
    low, high = pi_between(300, 12)
    assert low <= 3141592653589 and high >= 3141592653590 and high - low <= 20


def test_five_hundred_digits():
    start = time.thread_time()
    low, high = pi_between(840, 505)
    pi = pi_digits(505)
    assert low <= pi < high and high - low <= 20
    assert low // 10**7 == pi // 10**7
    assert time.thread_time() - start < 2


def test_the_results_are_whole_numbers_made_from_whole_numbers():
    assert all(type(x) is int for x in pi_between(3, 10))
    tree = ast.parse(Path(mod.__file__).read_text())
    for node in ast.walk(tree):
        assert not (isinstance(node, ast.Constant) and isinstance(node.value, float))
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            names = [a.name for a in node.names] + [getattr(node, "module", "") or ""]
            assert not {"fractions", "decimal", "mpmath", "pi"} & set(names), names
