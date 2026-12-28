import math

from _load import load_solution

_module = load_solution(__file__)
forward_difference = _module.forward_difference
central_difference = _module.central_difference


def test_a_line_has_its_slope_everywhere():
    for slope in (forward_difference, central_difference):
        assert math.isclose(slope(lambda x: 3 * x - 5, 2.0), 3.0, rel_tol=1e-9)


def test_the_two_points_by_hand():
    # For x^2 at 1 with a step of 0.5: from 1 to 2.25 ahead,
    # and from 0.25 to 2.25 across.
    assert math.isclose(forward_difference(lambda x: x * x, 1.0, 0.5), 2.5)
    assert math.isclose(central_difference(lambda x: x * x, 1.0, 0.5), 2.0)


def test_slopes_that_are_known():
    for f, df, x in (
        (math.sin, math.cos, 1.0),
        (math.exp, math.exp, -2.0),
        (math.log, lambda x: 1 / x, 3.0),
    ):
        assert math.isclose(forward_difference(f, x), df(x), rel_tol=1e-4)
        assert math.isclose(central_difference(f, x), df(x), rel_tol=1e-9)


def test_a_step_ten_times_smaller():
    def error(slope, eps):
        return abs(slope(math.exp, 1.0, eps) - math.e)

    # The forward error shrinks by 10, the central one by 100.
    assert math.isclose(
        error(forward_difference, 1e-2) / error(forward_difference, 1e-3),
        10,
        rel_tol=0.02,
    )
    assert math.isclose(
        error(central_difference, 1e-2) / error(central_difference, 1e-3),
        100,
        rel_tol=0.02,
    )


def test_a_step_that_is_too_small_does_harm():
    good, bad = (
        abs(central_difference(math.sin, 1.0, eps) - math.cos(1.0))
        for eps in (1e-5, 1e-13)
    )
    assert good < 1e-9 < bad


def test_at_a_kink_the_two_disagree():
    assert math.isclose(forward_difference(abs, 0.0), 1.0) and math.isclose(
        central_difference(abs, 0.0), 0.0, abs_tol=1e-12
    )


def test_two_calls_are_enough():
    for slope in (forward_difference, central_difference):
        calls = []
        slope(lambda x: calls.append(x) or x, 1.0)
        assert len(calls) == 2
