import ast
import math
from pathlib import Path

from _load import load_solution

mod = load_solution(__file__)
tail, head = mod.tail, mod.head
to_infinity, from_zero = mod.to_infinity, mod.from_zero


def close(x, y):
    return math.isclose(x, y, rel_tol=1e-10)


def test_powers_from_one_to_infinity():
    assert close(tail(2), 1) and close(tail(1.5), 2) and close(tail(11), 0.1)
    assert tail(1) == math.inf and tail(0.5) == math.inf


def test_powers_from_zero_to_one():
    assert close(head(0.5), 2) and close(head(0.25), 4 / 3)
    assert head(1) == math.inf and head(3) == math.inf


def test_the_two_parts_of_a_power_change_places():
    # y = x**-p is x = y**(-1/p): the same region, seen from the other axis.
    for p in (1.2, 2, 3.7):
        assert close(tail(p) + 1, head(1 / p))


def test_factorials_as_areas():
    for n in range(12):
        area = to_infinity(lambda x: x**n * math.exp(-x) if x < 700 else 0.0)
        assert close(area, math.factorial(n)), n


def test_areas_with_pi():
    assert close(
        to_infinity(lambda x: 1 / (1 + x * x) if x < 1e150 else 0.0), math.pi / 2
    )
    assert close(
        to_infinity(lambda x: math.exp(-(min(x, 1e9) ** 2))), math.sqrt(math.pi) / 2
    )
    assert close(to_infinity(lambda x: math.exp(-x) / math.sqrt(x)), math.sqrt(math.pi))
    assert close(to_infinity(lambda x: 1 / (math.sqrt(x) * (1 + x))), math.pi)


def test_a_function_that_falls_slowly():
    assert close(to_infinity(lambda x: (1 + x) ** -1.5), 2)


def test_functions_without_a_bound_at_zero():
    for b in (0.3, 1.0, 50.0):
        assert close(from_zero(lambda x: x**-0.5, b), 2 * math.sqrt(b))
        assert close(from_zero(lambda x: x**-0.75, b), 4 * b**0.25)
        assert math.isclose(from_zero(math.log, b), b * math.log(b) - b, rel_tol=1e-10)


def test_ordinary_functions_from_zero():
    assert close(from_zero(lambda x: x * x, 3), 9)
    assert close(from_zero(math.cos, 1), math.sin(1))


def test_few_calls_and_never_at_zero():
    for call in (to_infinity, lambda f: from_zero(f, 2)):
        seen = []

        def f(x):
            assert x > 0
            seen.append(x)
            return math.exp(-x)

        call(f)
        assert 10 < len(seen) <= 1000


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
