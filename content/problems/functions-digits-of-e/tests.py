import ast
import math
import time
from decimal import Decimal, localcontext
from fractions import Fraction
from pathlib import Path

from _load import load_solution

mod = load_solution(__file__)
between, digits = mod.between, mod.digits


def continued_fraction_of_e(terms):
    """e from its continued fraction 2; 1, 2, 1, 1, 4, 1, 1, 6, 1, ... as p / q."""
    numbers = [2] + [2 * (k // 3 + 1) if k % 3 == 1 else 1 for k in range(terms)]
    x = Fraction(numbers[-1])
    for a in reversed(numbers[:-1]):
        x = a + 1 / x
    return x


def test_the_first_bounds_by_hand():
    low, high = between(1)
    assert low == 2 and low < Fraction(2718281828, 10**9) < high <= 3
    assert between(3)[0] == Fraction(8, 3) and between(4)[0] == Fraction(65, 24)


def test_e_lies_between_the_two():
    e = continued_fraction_of_e(400)
    for n in range(1, 120):
        low, high = between(n)
        assert low < e < high, n


def test_the_two_are_close_to_each_other():
    for n in range(1, 60):
        low, high = between(n)
        assert isinstance(low, Fraction) and isinstance(high, Fraction)
        assert low == sum(Fraction(1, math.factorial(k)) for k in range(n + 1))
        assert 0 < high - low <= Fraction(1, n * math.factorial(n))


def test_the_first_digits_one_after_the_other():
    known = "2.7182818284590452353602874713526624977572470936999595749669676277"
    for n in range(1, 65):
        assert digits(n) == known[: n + 2], n


def test_a_thousand_digits_in_two_other_ways():
    e = continued_fraction_of_e(900)
    whole = e.numerator * 10**1000 // e.denominator
    assert digits(1000) == "2." + str(whole)[1:]
    with localcontext() as context:
        context.prec = 1020
        assert digits(1000) == str(Decimal(1).exp())[:1002]


def test_two_thousand_digits_in_time():
    start = time.thread_time()
    text = digits(2000)
    assert time.thread_time() - start < 1
    assert len(text) == 2002 and text.startswith(digits(1500))


def test_no_floats_and_no_other_library():
    for node in ast.walk(ast.parse(Path(mod.__file__).read_text())):
        assert not (isinstance(node, ast.Constant) and isinstance(node.value, float))
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            names = {a.name for a in node.names} | {getattr(node, "module", None)}
            assert not names & {"decimal", "mpmath", "sympy", "e", "exp"}
