import ast
import math
import random
from pathlib import Path

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
line, power_law, growth, which = mod.line, mod.power_law, mod.growth, mod.which


def close(found, want):
    return all(math.isclose(a, b, rel_tol=1e-6, abs_tol=1e-9)
               for a, b in zip(found, want, strict=True))


def test_points_that_lie_on_a_line():
    assert close(line([0, 1, 2, 5], [3, 5, 7, 13]), (2, 3))
    assert close(line([-1, 4, 7], [2, 2, 2]), (0, 2))


def test_the_best_line_for_scattered_points():
    rng = random.Random(0)
    for _ in range(50):
        us = [rng.uniform(-5, 5) for _ in range(8)]
        vs = [rng.uniform(-5, 5) for _ in range(8)]
        assert close(line(us, vs), np.polyfit(us, vs, 1))


def test_an_exact_power_law():
    for c, k in [(3, 2), (0.5, 1.5), (7, -1), (2, 0.25)]:
        xs = [0.1, 1, 2, 30, 500]
        ys = [c * x**k for x in xs]
        assert close(power_law(xs, ys), (c, k)) and which(xs, ys) == "power law"


def test_an_exact_exponential_growth():
    for c, b in [(3, 2), (100, 0.5), (0.01, 1.07)]:
        xs = [-2, 0, 1, 5, 12]
        ys = [c * b**x for x in xs]
        assert close(growth(xs, ys), (c, b)) and which(xs, ys) == "growth"


def test_the_law_of_kepler():
    # From the law of gravity: a year is 2 * pi * sqrt(a**3 / GM).
    distances = [5.79e10, 1.082e11, 1.496e11, 2.279e11, 7.786e11]
    years = [math.tau * math.sqrt(a**3 / 1.32712e20) for a in distances]
    c, k = power_law(distances, years)
    assert close((c, k), (math.tau / math.sqrt(1.32712e20), 1.5))


def test_the_unit_changes_only_the_factor():
    xs, ys = [1, 2, 4, 9], [2.1, 5.3, 16, 51]
    c, k = power_law(xs, ys)
    c2, k2 = power_law([1000 * x for x in xs], ys)
    assert math.isclose(k, k2, rel_tol=1e-6)
    assert math.isclose(c2, c / 1000**k, rel_tol=1e-6)


def test_noisy_data_are_told_apart():
    rng = random.Random(1)
    for _ in range(50):
        xs = [2**i for i in range(9)]
        k, b = rng.uniform(1, 3), rng.uniform(1.05, 1.2)
        noise = [rng.uniform(0.9, 1.1) for _ in xs]
        assert which(xs, [x**k * e for x, e in zip(xs, noise)]) == "power law"
        assert which(xs, [b**x * e for x, e in zip(xs, noise)]) == "growth"


def test_the_misfit_is_measured_in_the_logarithm_of_y():
    # The logarithms of y are nearly on a line over x, and x is a large number.
    xs = [1000, 2000, 3000, 4000]
    assert which(xs, [math.exp(v) for v in (1.05, 1.95, 3.05, 3.95)]) == "growth"


def test_no_power_law_through_zero():
    assert which([0, 1, 2, 3], [1, 2.1, 3.9, 8.2]) == "growth"
    assert which([-1, 1, 2, 3], [1, 2, 8, 27]) == "growth"


def test_no_function_that_fits_data():
    names = {n.name for node in ast.walk(ast.parse(Path(mod.__file__).read_text()))
             if isinstance(node, (ast.Import, ast.ImportFrom)) for n in node.names}
    assert not names & {"numpy", "scipy", "statistics", "linear_regression", "polyfit"}
