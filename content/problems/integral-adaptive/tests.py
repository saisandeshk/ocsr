import ast
import math
from pathlib import Path

from _load import load_solution

mod = load_solution(__file__)
integrate = mod.integrate


def check(f, a, b, exact, tolerance=1e-9):
    """Integrates, counts the calls, and compares with the known area."""
    calls = []

    def counted(x):
        assert a <= x <= b, f"{x} lies outside"
        calls.append(x)
        return f(x)

    value = integrate(counted, a, b, tolerance)
    assert len(calls) <= 6000, f"{len(calls)} calls"
    assert abs(value - exact) <= 10 * tolerance, f"{value} is not {exact}"
    return calls


def test_a_cubic_polynomial_is_exact():
    check(lambda x: x**3 - 2 * x + 1, 0, 2, 2)


def test_smooth_functions_with_known_areas():
    check(math.exp, -1, 2, math.exp(2) - math.exp(-1))
    check(math.sin, 0, math.pi, 2)
    check(lambda x: 1 / x, 1, 100, math.log(100))
    check(lambda x: 4 / (1 + x * x), 0, 1, math.pi, tolerance=1e-10)


def test_a_vertical_tangent_at_the_end():
    calls = check(math.sqrt, 0, 1, 2 / 3)
    # The places crowd where the function is steep.
    assert sum(x < 0.01 for x in calls) > 0.3 * len(calls)


def test_half_a_circle_with_two_steep_ends():
    check(lambda x: math.sqrt(max(0.0, 1 - x * x)), -1, 1, math.pi / 2)


def test_corners_in_the_middle():
    check(lambda x: abs(x - 1 / 3), 0, 1, 5 / 18)
    check(lambda x: abs(math.sin(x)), 0, 10, 7 + math.cos(10))


def test_a_narrow_peak_is_found():
    s = 1e-3
    exact = (math.atan(0.7 / s) + math.atan(0.3 / s)) / s
    check(lambda x: 1 / (s * s + (x - 0.3) ** 2), 0, 1, exact, tolerance=1e-5)


def test_zeros_at_the_first_places_do_not_fool():
    check(lambda x: math.sin(4 * math.pi * x) ** 2, 0, 1, 0.5)
    check(lambda x: math.sin(8 * math.pi * x) ** 2, 0, 1, 0.5)


def test_a_smooth_function_needs_few_calls():
    assert len(check(lambda x: x * x, 0, 1, 1 / 3)) <= 200


def test_a_rough_tolerance_costs_less():
    calls = [
        len(
            check(
                lambda x: math.exp(-50 * (x - 0.4) ** 2),
                0,
                1,
                math.sqrt(math.pi / 200)
                * (math.erf(math.sqrt(18)) + math.erf(math.sqrt(8))),
                tolerance,
            )
        )
        for tolerance in (1e-4, 1e-7, 1e-10)
    ]
    assert calls[0] < calls[1] < calls[2]


def test_no_integration_from_a_library():
    names = {
        n.name
        for node in ast.walk(ast.parse(Path(mod.__file__).read_text()))
        if isinstance(node, (ast.Import, ast.ImportFrom))
        for n in node.names
    }
    assert not any(
        n.split(".")[0] in ("scipy", "numpy", "quad", "mpmath") for n in names
    )
