import ast
import math
import random
from pathlib import Path

from _load import load_solution

mod = load_solution(__file__)
cos_sin, angle_of = mod.cos_sin, mod.angle_of

ONE = 1 << 40
OFF = 200


def test_the_angle_zero_and_a_quarter_turn():
    c, s = cos_sin(0)
    assert abs(c - ONE) <= OFF and abs(s) <= OFF
    c, s = cos_sin(round(math.pi / 2 * ONE))
    assert abs(c) <= OFF and abs(s - ONE) <= OFF


def test_cosine_and_sine_agree_with_the_library():
    rng = random.Random(0)
    for _ in range(500):
        x = rng.uniform(-math.pi / 2, math.pi / 2)
        c, s = cos_sin(round(x * ONE))
        assert abs(c - math.cos(x) * ONE) <= OFF, x
        assert abs(s - math.sin(x) * ONE) <= OFF, x


def test_the_angle_of_a_diagonal_is_an_eighth_of_a_turn():
    assert abs(angle_of(ONE, ONE) - math.pi / 4 * ONE) <= OFF
    assert abs(angle_of(ONE, -ONE) + math.pi / 4 * ONE) <= OFF


def test_angles_agree_with_the_library():
    rng = random.Random(1)
    for _ in range(500):
        r = 2 ** rng.uniform(-3, 19) * ONE
        x = rng.uniform(-1.57, 1.57)
        a, b = round(r * math.cos(x)), round(r * math.sin(x))
        assert abs(angle_of(a, b) - math.atan2(b, a) * ONE) <= OFF, (a, b)


def test_the_two_functions_undo_each_other():
    for k in range(-15, 16):
        angle = k * ONE // 10
        assert abs(angle_of(*cos_sin(angle)) - angle) <= 2 * OFF


def test_the_angles_of_a_triangle_make_a_half_turn():
    # Euler: arctan(1) + arctan(2) + arctan(3) is half a turn.
    total = sum(angle_of(ONE, k * ONE) for k in (1, 2, 3))
    assert abs(total - math.pi * ONE) <= 3 * OFF


def test_the_results_are_whole_numbers():
    assert all(type(v) is int for v in (*cos_sin(12345), angle_of(ONE, 7)))


def test_only_shifts_and_additions_are_used():
    tree = ast.parse(Path(mod.__file__).read_text())
    allowed = (ast.Add, ast.Sub, ast.LShift, ast.RShift, ast.USub, ast.UAdd, ast.Not)
    for function in tree.body:
        if not isinstance(function, ast.FunctionDef):
            continue
        for node in ast.walk(function):
            if isinstance(node, (ast.BinOp, ast.AugAssign, ast.UnaryOp)):
                if isinstance(getattr(node, "right", None), ast.Name) and (
                    node.right.id in ("int", "float")
                ):
                    continue
                assert isinstance(node.op, allowed), ast.unparse(node)
            assert not (
                isinstance(node, ast.Name) and node.id in ("math", "pow", "divmod")
            )
            assert not (
                isinstance(node, ast.Constant) and isinstance(node.value, float)
            )
