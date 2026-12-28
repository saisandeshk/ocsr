import math
from fractions import Fraction
from itertools import product

import pytest

from _load import load_solution

_module = load_solution(__file__)
count_solutions = _module.count_solutions
meet = _module.meet


def test_two_lines_that_cross():
    # x + y = 5 and x - y = 1
    assert meet((1, 1, 5), (1, -1, 1)) == (3, 2)


def test_lines_along_the_axes():
    assert meet((1, 0, 3), (0, 1, -4)) == (3, -4)
    assert meet((0, 5, 10), (2, 3, 7)) == (Fraction(1, 2), 2)


def test_the_result_is_an_exact_fraction():
    x, y = meet((3, 1, 1), (1, 3, 2))
    assert isinstance(x, Fraction) and isinstance(y, Fraction)
    assert (x, y) == (Fraction(1, 8), Fraction(5, 8))


def test_every_point_that_is_found_lies_on_both_lines():
    some = [
        line
        for line in product((-2, 0, 1, 3), (-1, 0, 2), (0, 5))
        if line[:2] != (0, 0)
    ]
    for one, two in product(some, some):
        if count_solutions(one, two) == 1:
            x, y = meet(one, two)
            assert (
                one[0] * x + one[1] * y == one[2] and two[0] * x + two[1] * y == two[2]
            ), (one, two)


def test_parallel_lines_have_no_point_in_common():
    for one, two in (
        ((1, 2, 3), (2, 4, 7)),
        ((0, 1, 2), (0, 2, 5)),
        ((1, 0, 2), (3, 0, 5)),
    ):
        assert count_solutions(one, two) == 0, (one, two)
        with pytest.raises(ValueError):
            meet(one, two)


def test_one_line_written_in_two_ways():
    for one, two in (
        ((1, 2, 3), (-2, -4, -6)),
        ((0, 1, 2), (0, 2, 4)),
        ((3, 0, 0), (1, 0, 0)),
    ):
        assert count_solutions(one, two) == math.inf, (one, two)
        with pytest.raises(ValueError):
            meet(one, two)


def test_large_numbers_stay_exact():
    n = 10**12
    assert count_solutions((n, n + 1, 1), (n + 1, n + 2, 1)) == 1
    assert meet((n, n + 1, 1), (n + 1, n + 2, 1)) == (-1, 1)
