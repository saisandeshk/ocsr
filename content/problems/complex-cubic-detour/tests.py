import ast
import math
import random
from pathlib import Path

from _load import load_solution

mod = load_solution(__file__)
roots, real_roots = mod.roots, mod.real_roots


def agree(found, want):
    """Every wanted number is found, each one once."""
    left, tol = list(found), 1e-9 * max(1, *(abs(x) for x in want))
    for x in want:
        best = min(left, key=lambda y: abs(x - y))
        if abs(x - best) > tol:
            return False
        left.remove(best)
    return not left


def equation(a, b):
    """p and q of the equation with the solutions a, b and -a - b."""
    c = -a - b
    return -(a * b + a * c + b * c), a * b * c


def test_the_equation_of_bombelli():
    r = math.sqrt(3)
    assert agree(real_roots(15, 4), [4, -2 - r, -2 + r])
    assert real_roots(15, 4) == sorted(real_roots(15, 4))


def test_the_equation_of_cardano():
    assert agree(real_roots(-6, 20), [2])
    assert agree(roots(-6, 20), [2, -1 + 3j, -1 - 3j])


def test_three_real_solutions_chosen_beforehand():
    rng = random.Random(0)
    for _ in range(200):
        a, b = rng.sample(range(-30, 31), 2)
        if len({a, b, -a - b}) == 3:
            p, q = equation(a, b)
            assert agree(real_roots(p, q), [a, b, -a - b]), (a, b)
            assert agree(roots(p, q), [a, b, -a - b]), (a, b)
            assert all(isinstance(x, float) for x in real_roots(p, q))


def test_a_pair_of_complex_solutions():
    rng = random.Random(1)
    for _ in range(200):
        z = complex(rng.uniform(-9, 9), rng.uniform(0.5, 9))
        p, q = equation(z, z.conjugate())
        p, q = p.real, q.real
        assert agree(roots(p, q), [z, z.conjugate(), -2 * z.real])
        assert agree(real_roots(p, q), [-2 * z.real])


def test_cube_roots_if_p_is_zero():
    assert agree(real_roots(0, 27), [3]) and agree(real_roots(0, -8), [-2])
    w = complex(-0.5, math.sqrt(3) / 2)
    assert agree(roots(0, 27), [3, 3 * w, 3 * w.conjugate()])
    assert agree(roots(0, -8), [-2, -2 * w, -2 * w.conjugate()])


def test_q_is_zero_or_both_are_zero():
    assert agree(roots(9, 0), [0, 3, -3]) and agree(roots(-4, 0), [0, 2j, -2j])
    assert agree(roots(0, 0), [0, 0, 0])


def test_a_solution_that_appears_twice():
    # (x - 1)**2 * (x + 2) and (x + 5)**2 * (x - 10)
    assert agree(roots(3, -2), [1, 1, -2]) and agree(roots(75, 250), [-5, -5, 10])


def test_a_negative_q_does_not_lose_digits():
    # Solutions of very different size: with the wrong sign u is nearly 0.
    p, q = equation(1000.0, 1e-3)
    assert agree(roots(p, q), [1000, 1e-3, -1000.001])
    x = real_roots(-1e-3, -1e6)
    assert len(x) == 1 and abs(x[0] ** 3 + 1e-3 * x[0] + 1e6) < 1e-3


def test_no_solver_from_a_library():
    names = {n.name for node in ast.walk(ast.parse(Path(mod.__file__).read_text()))
             if isinstance(node, (ast.Import, ast.ImportFrom)) for n in node.names}
    assert not names & {"numpy", "sympy", "scipy", "roots", "mpmath"}
