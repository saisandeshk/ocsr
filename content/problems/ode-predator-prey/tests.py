import ast
import math
import random
from pathlib import Path

from _load import load_solution

mod = load_solution(__file__)
level, once_around = mod.level, mod.once_around

CALM = (1.0, 0.1, 0.02, 0.6)


def close(x, y, rel=1e-5):
    return math.isclose(x, y, rel_tol=rel)


def period_from_the_level(x, y, rates):
    """The period without following the loop in time. With u = ln(x * c / d) and
    w = b * y - a the two halves of the loop are found from the level alone:
    dt = du / (a - b * y), and y comes from the level by bisection."""
    a, b, c, d = rates
    v = level(x, y, rates)

    def rest(x):  # what is left for b * y - a * ln(y)
        return v - c * x + d * math.log(x)

    def solve_y(x, above):
        goal, low, high = rest(x), a / b, a / b
        while b * high - a * math.log(high) < goal:
            high = high * 1.5 if above else high / 1.5
        for _ in range(60):
            middle = (low + high) / 2
            if b * middle - a * math.log(middle) < goal:
                low = middle
            else:
                high = middle
        return low

    least = a - a * math.log(a / b)

    def end(factor):  # the smallest or largest x of the loop
        low, high = d / c, d / c
        while rest(high) > least:
            high *= factor
        for _ in range(60):
            middle = (low + high) / 2
            low, high = (middle, high) if rest(middle) > least else (low, middle)
        return math.log(low)

    left, right, n, total = end(0.5), end(2), 200, 0.0
    for k in range(
        n
    ):  # u = middle + half * sin(s) removes the infinite slope at the ends
        s = math.pi * ((k + 0.5) / n - 0.5)
        u = (left + right) / 2 + (right - left) / 2 * math.sin(s)
        width = (right - left) / 2 * math.cos(s) * math.pi / n
        for above in (True, False):
            total += width / abs(a - b * solve_y(math.exp(u), above))
    return total


def test_the_level_by_hand():
    assert close(level(1, 1, (3, 2, 5, 7)), 7)
    e = math.e
    assert close(level(e, e, (3, 2, 5, 7)), 5 * e - 7 + 2 * e - 3)


def test_the_level_does_not_change_along_a_solution():
    rng = random.Random(0)
    for _ in range(50):
        rates = tuple(rng.uniform(0.1, 2) for _ in range(4))
        a, b, c, d = rates
        x, y, h = rng.uniform(0.2, 5), rng.uniform(0.2, 5), 1e-5
        dx, dy = h * x * (a - b * y), h * y * (c * x - d)
        change = level(x + dx, y + dy, rates) - level(x - dx, y - dy, rates)
        assert abs(change) < 1e-9


def test_a_tiny_loop_has_a_known_period():
    # Close to the point of rest it is a harmonic oscillator.
    period, x, y = once_around(30.01, 10, CALM)
    assert close(period, math.tau / math.sqrt(1.0 * 0.6), rel=1e-4)
    assert close(x, 30) and close(y, 10)


def test_the_period_agrees_with_the_level():
    for x, y, rates in [(40, 9, CALM), (100, 10, CALM), (2, 1, (1, 1, 1, 1))]:
        assert close(
            once_around(x, y, rates)[0], period_from_the_level(x, y, rates), 1e-4
        )


def test_the_means_are_the_same_for_every_loop():
    for x, y in [(40, 9), (100, 10), (30, 2), (10, 10)]:
        _, mean_x, mean_y = once_around(x, y, CALM)
        assert close(mean_x, 30) and close(mean_y, 10), (x, y)


def test_every_start_on_a_loop_gives_the_same():
    # This point lies on the loop through (40, 9): found by its level.
    low, high = 10.0, 30.0
    for _ in range(60):
        middle = (low + high) / 2
        low, high = (
            (middle, high)
            if level(30, middle, CALM) < level(40, 9, CALM)
            else (low, middle)
        )
    first, second = once_around(40, 9, CALM), once_around(30, low, CALM)
    assert all(close(p, q) for p, q in zip(first, second))


def test_fishing_helps_the_prey():
    a, b, c, d = CALM
    _, prey, hunters = once_around(40, 9, CALM)
    _, prey2, hunters2 = once_around(40, 9, (a - 0.2, b, c, d + 0.2))
    assert prey2 > prey and hunters2 < hunters
    assert close(prey2, 40) and close(hunters2, 8)


def test_no_library_for_differential_equations():
    names = {
        n.name
        for node in ast.walk(ast.parse(Path(mod.__file__).read_text()))
        if isinstance(node, (ast.Import, ast.ImportFrom))
        for n in node.names
    }
    assert not any(n.split(".")[0] in ("scipy", "solve_ivp", "odeint") for n in names)
