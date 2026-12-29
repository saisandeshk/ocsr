import copy
import random
from math import inf

from _load import load_solution

mod = load_solution(__file__)
value, split, run = mod.value, mod.split, mod.run

UP = ("set", "i", ("+", "i", 1))


def execute(program, cells, fuel):
    """Runs a program with real numbers. False if it takes too many steps."""

    def number(expr):
        if isinstance(expr, tuple):
            left, right = number(expr[1]), number(expr[2])
            return left + right if expr[0] == "+" else left - right
        return cells[expr] if isinstance(expr, str) else expr

    for statement in program:
        fuel[0] -= 1
        if fuel[0] < 0:
            return False
        if statement[0] == "set":
            cells[statement[1]] = number(statement[2])
        elif statement[0] == "if":
            _, x, limit, then, other = statement
            if not execute(then if cells[x] < limit else other, cells, fuel):
                return False
        else:
            _, x, limit, body = statement
            while cells[x] < limit:
                fuel[0] -= 1
                if fuel[0] < 0 or not execute(body, cells, fuel):
                    return False
    return True


def random_expr(rng, depth=2):
    if depth == 0 or rng.random() < 0.4:
        return rng.choice(["x", "y", "z", rng.randint(-4, 4)])
    sign = rng.choice("+-")
    return sign, random_expr(rng, depth - 1), random_expr(rng, depth - 1)


def random_program(rng, depth=2):
    program = []
    for _ in range(rng.randint(1, 3)):
        kind = rng.choice(["set", "set", "if", "while"]) if depth else "set"
        x, limit = rng.choice("xyz"), rng.randint(-5, 8)
        if kind == "set":
            program.append(("set", x, random_expr(rng)))
        elif kind == "if":
            then, other = random_program(rng, depth - 1), random_program(rng, depth - 1)
            program.append(("if", x, limit, then, other))
        else:
            up = ("set", x, ("+", x, rng.randint(1, 3)))
            program.append(("while", x, limit, [*random_program(rng, depth - 1), up]))
    return program


def test_a_sum_and_a_difference_of_intervals():
    state = {"x": (1, 3), "y": (10, 20)}
    assert value(7, state) == (7, 7) and value("y", state) == (10, 20)
    assert value(("+", "x", "y"), state) == (11, 23)
    assert value(("-", "y", "x"), state) == (7, 19)
    assert value(("-", 0, ("-", "x", "x")), state) == (-2, 2)


def test_intervals_without_an_end():
    state = {"x": (0, inf), "y": (-inf, inf)}
    assert value(("-", 5, "x"), state) == (-inf, 5)
    assert value(("-", "x", "x"), state) == (-inf, inf)
    assert value(("+", "x", "y"), state) == (-inf, inf)


def test_a_condition_cuts_an_interval_in_two():
    state = {"x": (0, 9), "y": (1, 2)}
    assert split(state, "x", 4) == (
        {"x": (0, 3), "y": (1, 2)},
        {"x": (4, 9), "y": (1, 2)},
    )
    assert split(state, "x", 0) == (None, state)
    assert split(state, "x", 10) == (state, None)
    assert split(state, "x", 9) == (
        {"x": (0, 8), "y": (1, 2)},
        {"x": (9, 9), "y": (1, 2)},
    )


def test_both_branches_are_joined():
    program = [("if", "x", 0, [("set", "y", 5)], [("set", "y", ("+", "x", 100))])]
    assert run(program, {"x": (-3, 2), "y": (0, 0)}) == {"x": (-3, 2), "y": (5, 102)}


def test_a_branch_that_no_run_takes_adds_nothing():
    program = [("if", "x", 10, [("set", "y", 1)], [("set", "y", 1000)])]
    assert run(program, {"x": (0, 9), "y": (0, 0)}) == {"x": (0, 9), "y": (1, 1)}


def test_a_loop_of_a_billion_rounds():
    program = [("while", "i", 10**9, [("set", "last", "i"), UP])]
    got = run(program, {"i": (0, 0), "last": (0, 0)})
    assert got == {"i": (10**9, 10**9), "last": (0, 10**9 - 1)}


def test_a_border_that_nothing_holds_goes_to_infinity():
    down = ("set", "d", ("-", "d", 2))
    got = run([("while", "i", 10, [down, UP])], {"i": (0, 4), "d": (7, 8)})
    assert got == {"i": (10, 10), "d": (-inf, 8)}


def test_a_step_of_three_can_go_past_the_limit():
    program = [("while", "i", 10, [("set", "i", ("+", "i", 3))])]
    assert run(program, {"i": (0, 0)}) == {"i": (10, 12)}


def test_a_loop_that_may_not_be_entered():
    program = [("while", "i", 10, [UP])]
    assert run(program, {"i": (20, 30)}) == {"i": (20, 30)}
    assert run(program, {"i": (5, 30)}) == {"i": (10, 30)}


def test_nothing_comes_after_a_loop_without_an_end():
    forever = ("while", "i", 10, [("set", "i", 0)])
    state = {"i": (0, 0), "y": (1, 1)}
    assert run([forever, ("set", "y", 2)], state) is None
    # In a branch, only the other one is left.
    program = [("if", "y", 5, [forever], [("set", "i", 3)])]
    assert run(program, {"i": (0, 0), "y": (1, 9)}) == {"i": (3, 3), "y": (5, 9)}
    assert run(program, None) is None


def test_a_loop_inside_a_loop():
    inner = ("while", "j", 5, [("set", "j", ("+", "j", 1))])
    program = [("while", "i", 100, [("set", "j", 0), inner, UP])]
    assert run(program, {"i": (0, 0), "j": (0, 0)}) == {"i": (100, 100), "j": (0, 5)}


def test_no_real_run_leaves_the_intervals():
    rng = random.Random(0)
    ended = 0
    for _ in range(300):
        program = random_program(rng)
        start = {}
        for v in "xyz":
            low = rng.randint(-6, 6)
            start[v] = (low, low + rng.randint(0, 5))
        after = run(program, start)
        for _ in range(10):
            cells = {v: rng.randint(*start[v]) for v in start}
            if execute(program, cells, [2000]):
                ended += 1
                assert after is not None
                assert all(after[v][0] <= n <= after[v][1] for v, n in cells.items())
    assert ended > 1000


def test_the_state_and_the_program_stay_as_they_are():
    program = [("if", "i", 3, [UP], [("set", "i", 0)]), ("while", "i", 9, [UP])]
    state = {"i": (0, 7)}
    before = copy.deepcopy((program, state))
    run(program, state)
    split(state, "i", 4)
    assert (program, state) == before
