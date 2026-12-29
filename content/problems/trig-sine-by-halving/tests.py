import ast
import math
import random
from pathlib import Path

from _load import load_solution

mod = load_solution(__file__)
add, halve, point = mod.add, mod.halve, mod.point


def close(p, q, tol=1e-12):
    return abs(p[0] - q[0]) <= tol and abs(p[1] - q[1]) <= tol


def on_circle(x):
    return math.cos(x), math.sin(x)


def test_adding_two_quarter_turns():
    assert close(add((0, 1), (0, 1)), (-1, 0))
    assert close(add((0, 1), (0, -1)), (1, 0))
    assert close(add((0.6, 0.8), (1, 0)), (0.6, 0.8))


def test_adding_agrees_with_the_library():
    rng = random.Random(0)
    for _ in range(200):
        a, b = rng.uniform(-9, 9), rng.uniform(-9, 9)
        assert close(add(on_circle(a), on_circle(b)), on_circle(a + b))


def test_the_half_of_a_half_turn():
    assert close(halve((-1.0, 0.0)), (0, 1))
    assert close(halve((0.0, 1.0)), (math.sqrt(0.5), math.sqrt(0.5)))


def test_a_half_added_to_itself_is_the_whole():
    for k in range(1, 100):
        p = on_circle(math.pi * k / 100)
        h = halve(p)
        assert close(add(h, h), p) and h[0] > 0 and h[1] > 0


def test_small_angles_keep_their_digits():
    p = (-1.0, 0.0)
    for k in range(1, 201):
        p = halve(p)
        assert math.isclose(p[1], math.sin(math.pi / 2**k), rel_tol=1e-12), k


def test_known_points_of_the_circle():
    r = math.sqrt(3) / 2
    for turn, want in [(0, (1, 0)), (0.25, (0, 1)), (0.5, (-1, 0)), (0.75, (0, -1)),
                       (1 / 12, (r, 0.5)), (1 / 3, (-0.5, r)), (7 / 12, (-r, -0.5))]:
        assert close(point(turn), want), turn


def test_points_agree_with_the_library():
    rng = random.Random(1)
    for turn in [rng.random() for _ in range(300)] + [1e-9, 1 - 2**-53, 2**-40]:
        assert close(point(turn), on_circle(2 * math.pi * turn)), turn


def test_after_360_steps_of_one_degree_one_is_back():
    step = point(1 / 360)
    p = (1.0, 0.0)
    for _ in range(360):
        p = add(p, step)
    assert close(p, (1, 0))


def test_nothing_from_the_library_but_the_root():
    tree = ast.parse(Path(mod.__file__).read_text())
    forbidden = {"sin", "cos", "tan", "asin", "acos", "atan", "atan2", "pi", "tau",
                 "exp", "cmath", "numpy", "radians", "hypot", "sinpi", "e", "rect"}
    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute):
            assert node.attr not in forbidden, node.attr
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            names = {a.name for a in node.names} | {getattr(node, "module", None)}
            assert not names & forbidden, names
