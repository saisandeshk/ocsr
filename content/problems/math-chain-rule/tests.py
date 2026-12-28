import math

import numpy as np

from _load import load_solution

chain = load_solution(__file__).chain

SQUARE = (lambda x: x * x, lambda x: 2 * x)
SINE = (math.sin, math.cos)
EXP = (math.exp, math.exp)
SIGMOID = (
    lambda x: 1 / (1 + math.exp(-x)),
    lambda x: math.exp(-x) / (1 + math.exp(-x)) ** 2,
)


def line(a, b):
    return (lambda x: a * x + b, lambda x: a)


def measured(steps, x, h=1e-5):
    """The slope from two points close to x, without any derivative."""

    def whole(x):
        for f, _ in steps:
            x = f(x)
        return x

    return (whole(x + h) - whole(x - h)) / (2 * h)


def test_a_single_function():
    assert chain([SQUARE], 3) == (9, 6)


def test_two_lines_multiply_their_slopes():
    assert chain([line(2, 1), line(5, -3)], 4) == (42, 10)


def test_the_first_pair_is_applied_first():
    assert chain([SQUARE, line(3, 0)], 2) == (12, 12)
    assert chain([line(3, 0), SQUARE], 2) == (36, 36)


def test_each_slope_is_taken_where_the_value_arrives():
    # (x^2)^2 = x^4, and its slope is 4 x^3.
    assert chain([SQUARE, SQUARE], 3) == (81, 108)
    assert chain([SQUARE, SQUARE, SQUARE], 2) == (256, 1024)


def test_no_function_changes_nothing():
    assert chain([], 7.5) == (7.5, 1)


def test_agrees_with_the_slope_between_two_points():
    steps = [line(1.5, -0.2), SINE, EXP, SQUARE, SIGMOID, line(-4, 1)]
    for x in (-1.3, 0.0, 0.4, 2.1):
        value, slope = chain(steps, x)
        assert np.isclose(
            value, -4 * SIGMOID[0](math.exp(math.sin(1.5 * x - 0.2)) ** 2) + 1
        )
        assert np.isclose(slope, measured(steps, x), atol=1e-7), x


def test_a_flat_place_stops_everything_behind_it():
    assert chain([SQUARE, EXP, line(100, 0)], 0) == (100, 0)


def test_fifty_steps_with_one_call_each():
    calls = []

    def f(x):
        calls.append("f")
        return 0.8 * x + 1

    def df(x):
        calls.append("df")
        return 0.8

    value, slope = chain([(f, df)] * 50, 5.0)
    assert np.isclose(value, 5.0) and np.isclose(slope, 0.8**50)
    assert calls.count("f") == 50 and calls.count("df") == 50
