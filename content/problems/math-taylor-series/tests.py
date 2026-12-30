import math

import numpy as np

from _load import load_solution

sine = load_solution(__file__).sine


def test_two_terms_by_hand():
    # 1 - 1/6. The next term is 1/120.
    value, terms = sine(1.0, 0.1)
    assert terms == 2 and np.isclose(value, 5 / 6)


def test_the_third_term_is_added_again():
    value, terms = sine(1.0, 0.001)
    assert terms == 3 and np.isclose(value, 1 - 1 / 6 + 1 / 120)


def test_at_zero_there_is_nothing_to_add():
    assert sine(0.0, 1e-9) == (0, 0)
    assert sine(0.001, 0.01) == (0, 0)


def test_as_many_terms_as_are_needed_and_no_more():
    for x in (0.3, 1.0, 2.5, 7.0):
        for tolerance in (0.5, 1e-3, 1e-8, 1e-13):
            sizes = [x ** (2 * k + 1) / math.factorial(2 * k + 1) for k in range(40)]
            last = max([k for k in range(40) if sizes[k] >= tolerance], default=-1)
            if sizes[0] >= tolerance:
                assert sine(x, tolerance)[1] == last + 1, (x, tolerance)


def test_a_term_as_large_as_the_tolerance_is_added():
    assert sine(0.5, 0.5) == (0.5, 1)


def test_the_error_stays_below_the_tolerance():
    for x in np.linspace(-10, 10, 81):
        for tolerance in (1.0, 0.1, 1e-4, 1e-9):
            assert abs(sine(x, tolerance)[0] - math.sin(x)) < tolerance + 1e-11, (
                x,
                tolerance,
            )


def test_the_terms_may_grow_before_they_shrink():
    value, terms = sine(10.0, 1e-10)
    assert np.isclose(value, math.sin(10.0), atol=1e-9) and terms > 15


def test_a_negative_angle_turns_the_sign():
    for x in (0.7, 3.0):
        (up, n), (down, m) = sine(x, 1e-12), sine(-x, 1e-12)
        assert np.isclose(up, -down) and n == m
