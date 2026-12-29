import copy
import random

from _load import load_solution

mod = load_solution(__file__)
value, inputs_below, paths = mod.value, mod.inputs_below, mod.paths


def execute(program, x, steps):
    """Runs the program with one real input. Returns how it ends, and its way."""
    cells, at, way = {"x": x}, 0, []

    def number(expr):
        if isinstance(expr, tuple):
            left, right = number(expr[1]), number(expr[2])
            return {"+": left + right, "-": left - right, "*": left * right}[expr[0]]
        return cells[expr] if isinstance(expr, str) else expr

    while at < len(program) and program[at][0] != "crash":
        if len(way) == steps:
            return "unfinished", tuple(way)
        if program[at][0] == "set":
            way.append(at)
            cells[program[at][1]] = number(program[at][2])
            at += 1
        else:
            _, left, right, target = program[at]
            yes = number(left) < number(right)
            way.append((at, yes))
            at = target if yes else at + 1
    return "end" if at == len(program) else "crash", tuple(way)


def one_by_one(program, low, high, steps):
    """The same answer, by trying every input: neighbors with the same way together."""
    groups = []
    for x in range(low, high + 1):
        end, way = execute(program, x, steps)
        if groups and groups[-1][2:] == [end, way]:
            groups[-1][1] = x
        else:
            groups.append([x, x, end, way])
    return [(a, b, end) for a, b, end, _ in groups]


def random_expr(rng, names, depth=2):
    kind = rng.choice(["name", "number", "+", "-", "*"]) if depth else "name"
    if kind == "name":
        return rng.choice(names)
    if kind == "number":
        return rng.randint(-9, 9)
    right = random_expr(rng, names, depth - 1)
    if kind == "*":
        return "*", rng.randint(-3, 3), right
    return kind, random_expr(rng, names, depth - 1), right


def random_program(rng):
    n, names = rng.randint(3, 9), ["x", "y"]
    program = [("set", "y", random_expr(rng, ["x"]))]
    for _ in range(n):
        kind = rng.choice(["set", "if", "if", "crash"])
        if kind == "set":
            program.append(("set", rng.choice(names), random_expr(rng, names)))
        elif kind == "if":
            left, right = random_expr(rng, names), random_expr(rng, names)
            program.append(("if", left, right, rng.randint(0, n + 1)))
        else:
            program.append(("crash",))
    return program


def test_expressions_become_a_times_x_plus_b():
    state = {"x": (1, 0), "y": (2, 5)}
    assert value(7, state) == (0, 7) and value("y", state) == (2, 5)
    assert value(("+", "x", ("-", 1, "y")), state) == (-1, -4)
    assert value(("*", -3, ("+", "y", 1)), state) == (-6, -18)


def test_the_inputs_that_fulfill_a_condition():
    x = (1, 0)
    assert inputs_below(x, (0, 4), -100, 100) == (-100, 3)
    assert inputs_below((0, 4), x, -100, 100) == (5, 100)
    assert inputs_below((3, 0), (0, 10), -100, 100) == (-100, 3)
    assert inputs_below((3, 0), (0, 9), -100, 100) == (-100, 2)
    assert inputs_below((-3, 0), (0, 10), -100, 100) == (-3, 100)
    assert inputs_below((3, 0), (0, -10), -100, 100) == (-100, -4)


def test_a_condition_without_the_input_holds_always_or_never():
    assert inputs_below((2, 1), (2, 2), 5, 8) == (5, 8)
    first, last = inputs_below((2, 2), (2, 2), 5, 8)
    assert first > last


def test_every_small_condition_agrees_with_trying():
    for a in range(-4, 5):
        for b in range(-7, 8):
            for c in (-2, 0, 3):
                want = [x for x in range(-10, 11) if a * x + b < c * x + 1]
                first, last = inputs_below((a, b), (c, 1), -10, 10)
                assert list(range(first, last + 1)) == want


def test_a_program_without_a_branch_has_one_way():
    assert paths([("set", "y", ("+", "x", 1))], -5, 5) == [(-5, 5, "end")]
    assert paths([("crash",)], 0, 3) == [(0, 3, "crash")]
    assert paths([], 0, 3) == [(0, 3, "end")]


def test_one_input_among_four_billion():
    program = [
        ("set", "y", ("+", ("*", 7, "x"), 3)),
        ("if", "y", 7_000_003, 4),
        ("if", 7_000_003, "y", 4),
        ("crash",),
    ]
    big = 2**31
    assert paths(program, -big, big - 1) == [
        (-big, 999_999, "end"),
        (1_000_000, 1_000_000, "crash"),
        (1_000_001, big - 1, "end"),
    ]
    # 7x + 3 is never 7,000,004.
    program[1:3] = [("if", "y", 7_000_004, 4), ("if", 7_000_004, "y", 4)]
    assert [end for *_, end in paths(program, -big, big - 1)] == ["end", "end"]


def test_the_input_may_be_overwritten():
    program = [("set", "x", ("-", 10, "x")), ("if", "x", 3, 3), ("crash",)]
    assert paths(program, 0, 20) == [(0, 7, "crash"), (8, 20, "end")]


def test_a_loop_gives_one_way_for_each_number_of_rounds():
    # while i < x: i = i + 1
    program = [
        ("set", "i", 0),
        ("if", "i", "x", 3),
        ("if", 0, 1, 5),
        ("set", "i", ("+", "i", 1)),
        ("if", 0, 1, 1),
    ]
    assert paths(program, -3, 3) == [
        (-3, 0, "end"),
        (1, 1, "end"),
        (2, 2, "end"),
        (3, 3, "end"),
    ]
    got = paths(program, 0, 10**9, steps=12)
    assert got == [
        (0, 0, "end"),
        (1, 1, "end"),
        (2, 2, "end"),
        (3, 3, "end"),
        (4, 10**9, "unfinished"),
    ]


def test_the_limit_counts_what_was_run():
    # Two instructions, and then the end: two steps are enough, one is not.
    program = [("set", "y", 1), ("set", "z", 2)]
    assert paths(program, 0, 0, steps=2) == [(0, 0, "end")]
    assert paths(program, 0, 0, steps=1) == [(0, 0, "unfinished")]
    assert paths([("set", "y", 1), ("crash",)], 0, 0, steps=1) == [(0, 0, "crash")]


def test_ways_that_nobody_can_take_are_dropped():
    # The same question forty times has two ways of answers, and not 2**40.
    program = [("if", "x", 5, i + 1) for i in range(40)]
    assert paths(program, 0, 9) == [(0, 4, "end"), (5, 9, "end")]


def test_random_programs_agree_with_every_single_input():
    rng = random.Random(0)
    ends = set()
    for _ in range(400):
        program = random_program(rng)
        got = paths(program, -25, 25, steps=15)
        want = one_by_one(program, -25, 25, 15)
        assert got == want, program
        ends |= {end for *_, end in got}
    assert ends == {"end", "crash", "unfinished"}


def test_the_program_stays_as_it_is():
    program = [("set", "x", ("*", 2, "x")), ("if", "x", 4, 3), ("crash",)]
    before = copy.deepcopy(program)
    paths(program, 0, 5)
    assert program == before
