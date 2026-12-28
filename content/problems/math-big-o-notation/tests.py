import math

import numpy as np

from _load import load_solution

_module = load_solution(__file__)
holds_from = _module.holds_from
smallest_factor = _module.smallest_factor


def test_two_curves_that_cross_once():
    # 10 n <= n^2 from 10 on, where both are 100.
    assert holds_from(lambda n: 10 * n, lambda n: n * n, 1, 1000) == 10


def test_a_larger_factor_lets_it_hold_earlier():
    found = [
        holds_from(lambda n: 60 * n, lambda n: n * n, C, 1000) for C in (1, 2, 6, 60)
    ]
    assert found == [60, 30, 10, 1]


def test_an_early_win_does_not_count():
    # Below at 1 to 3, above at 4 to 7, below from 8 on.
    f = lambda n: 5 if 4 <= n < 8 else 1
    assert holds_from(f, lambda n: 2, 1, 50) == 8


def test_a_single_late_exception_moves_it_behind():
    assert holds_from(lambda n: 100 if n == 73 else 0, lambda n: 1, 1, 80) == 74


def test_nothing_is_found_if_it_fails_at_the_limit():
    assert holds_from(lambda n: n * n, lambda n: n, 10, 100) is None
    assert holds_from(lambda n: n * n, lambda n: n, 100, 100) == 1


def test_the_limit_alone_can_be_enough():
    assert holds_from(lambda n: 1 if n == 9 else 5, lambda n: 1, 1, 9) == 9
    assert holds_from(lambda n: 1, lambda n: 1, 1, 1) == 1


def test_the_factor_for_a_polynomial():
    # 3 + 5/n is largest at the smallest n.
    f, g = (lambda n: 3 * n * n + 5 * n), (lambda n: n * n)
    assert np.isclose(smallest_factor(f, g, 1, 500), 8)
    assert np.isclose(smallest_factor(f, g, 50, 500), 3.1)


def test_the_largest_quotient_can_lie_anywhere():
    # log2(n) / n is largest at 3, and among the sizes from 1 to 2 at 2.
    assert np.isclose(smallest_factor(math.log2, lambda n: n, 1, 100), math.log2(3) / 3)
    assert np.isclose(smallest_factor(math.log2, lambda n: n, 1, 2), 0.5)


def test_the_two_answers_fit_together():
    f, g = (lambda n: 40 * n + 900), (lambda n: n * math.log2(n + 1))
    for n0 in (5, 77, 300):
        assert (
            holds_from(f, g, smallest_factor(f, g, n0, 2000) * (1 + 1e-12), 2000) == n0
        )
