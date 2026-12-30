import copy
import itertools
import random

from _load import load_solution

mod = load_solution(__file__)
substitute, weakest = mod.substitute, mod.weakest
counterexample = mod.counterexample


def value(expr, state):
    if isinstance(expr, str):
        return state[expr]
    if isinstance(expr, int):
        return expr
    kind, *parts = expr
    v = [value(p, state) for p in parts]
    if kind == "not":
        return not v[0]
    return {
        "+": lambda a, b: a + b,
        "-": lambda a, b: a - b,
        "*": lambda a, b: a * b,
        "==": lambda a, b: a == b,
        "<=": lambda a, b: a <= b,
        "and": lambda a, b: bool(a and b),
        "implies": lambda a, b: bool(b or not a),
    }[kind](*v)


def execute(program, state):
    """The state after a program, or None if one of its assertions fails."""
    for kind, *parts in program:
        if kind == "set":
            state = {**state, parts[0]: value(parts[1], state)}
        elif kind == "assert":
            if not value(parts[0], state):
                return None
        elif kind == "if":
            state = execute(parts[1] if value(parts[0], state) else parts[2], state)
            if state is None:
                return None
        else:
            while value(parts[0], state):
                state = execute(parts[2], state)
                if state is None:
                    return None
    return state


def all_states(**ranges):
    return [dict(zip(ranges, v)) for v in itertools.product(*ranges.values())]


CUBE = all_states(x=range(-3, 4), y=range(-3, 4), z=range(-3, 4))


def random_expr(rng, depth=2):
    if depth == 0 or rng.random() < 0.3:
        return rng.choice(["x", "y", "z", rng.randint(-2, 2)])
    kind = rng.choice("+-*")
    return kind, random_expr(rng, depth - 1), random_expr(rng, depth - 1)


def random_formula(rng):
    plain = rng.choice(["==", "<=", "<="]), random_expr(rng), random_expr(rng, 1)
    return ("not", plain) if rng.random() < 0.3 else plain


def random_program(rng, depth=2):
    program = []
    for _ in range(rng.randint(0, 3)):
        kind = rng.choice(["set", "set", "set", "assert", "if"]) if depth else "set"
        if kind == "set":
            program.append(("set", rng.choice("xyz"), random_expr(rng)))
        elif kind == "assert":
            program.append(("assert", random_formula(rng)))
        else:
            inside = [random_program(rng, depth - 1) for _ in range(2)]
            program.append(("if", random_formula(rng), *inside))
    return program


# s = 0, i = 0; while not n <= i: i = i + 1; s = s + i
def summing(invariant):
    body = [("set", "i", ("+", "i", 1)), ("set", "s", ("+", "s", "i"))]
    loop = "while", ("not", ("<=", "n", "i")), invariant, body
    return [("set", "s", 0), ("set", "i", 0), loop]


TWICE = "==", ("*", 2, "s"), ("*", "n", ("+", "n", 1))
SO_FAR = "==", ("*", 2, "s"), ("*", "i", ("+", "i", 1))
SUMS = all_states(n=range(-2, 5), i=range(-2, 6), s=range(-2, 16))


def test_every_x_is_replaced_and_nothing_else():
    expr = "<=", ("+", "x", ("*", "x", "y")), ("-", 3, "xx")
    want = "<=", ("+", ("-", "x", 1), ("*", ("-", "x", 1), "y")), ("-", 3, "xx")
    assert substitute(expr, "x", ("-", "x", 1)) == want
    assert substitute("x", "x", 5) == 5 and substitute(7, "x", 5) == 7


def test_an_assignment_goes_into_the_goal():
    before, always = weakest([("set", "x", ("+", "x", 1))], ("<=", "x", 10))
    assert before == ("<=", ("+", "x", 1), 10) and always == []
    assert weakest([], ("<=", "x", 10)) == (("<=", "x", 10), [])


def test_the_last_line_comes_first():
    program = [("set", "x", ("+", "x", 1)), ("set", "y", ("*", "x", "x"))]
    before, _ = weakest(program, ("==", "y", 9))
    one_more = "+", "x", 1
    assert before == ("==", ("*", one_more, one_more), 9)


def test_two_variables_change_places():
    program = [
        ("set", "x", ("+", "x", "y")),
        ("set", "y", ("-", "x", "y")),
        ("set", "x", ("-", "x", "y")),
    ]
    start = "and", ("==", "x", "a"), ("==", "y", "b")
    goal = "and", ("==", "x", "b"), ("==", "y", "a")
    states = all_states(x=range(4), y=range(4), a=range(4), b=range(4))
    assert counterexample(start, program, goal, states) is None
    # Without the last line, x is a + b, and that is b only for a = 0.
    found = counterexample(start, program[:2], goal, states)
    assert found == {"x": 1, "y": 0, "a": 1, "b": 0}


def test_each_branch_has_its_own_condition():
    # y becomes the absolute value of x.
    program = [
        ("if", ("<=", 0, "x"), [("set", "y", "x")], [("set", "y", ("-", 0, "x"))])
    ]
    before, _ = weakest(program, ("<=", 2, "y"))
    assert [s["x"] for s in CUBE[::49] if value(before, s)] == [-3, -2, 2, 3]


def test_an_assertion_has_to_hold_where_it_stands():
    program = [("assert", ("<=", "x", 2)), ("set", "x", ("+", "x", 5))]
    before, _ = weakest(program, ("<=", 0, "x"))
    assert [s["x"] for s in CUBE[::49] if value(before, s)] == [-3, -2, -1, 0, 1, 2]


def test_it_holds_before_exactly_where_the_run_ends_well():
    rng = random.Random(0)
    both = 0
    for _ in range(150):
        program, goal = random_program(rng), random_formula(rng)
        before, always = weakest(program, goal)
        assert always == []
        ends = []
        for s in CUBE[::3]:
            after = execute(program, s)
            ends.append(after is not None and bool(value(goal, after)))
            assert bool(value(before, s)) == ends[-1], (program, goal, s)
        both += len(set(ends)) == 2
    assert both > 50


def test_a_loop_is_replaced_by_its_invariant():
    good = "and", SO_FAR, ("<=", "i", "n")
    before, always = weakest(summing(good)[2:], TWICE)
    assert before == good and len(always) == 2
    assert all(value(f, s) for f in always for s in SUMS)


def test_every_loop_of_a_program_gives_its_two_formulas():
    body = [("set", "x", ("+", "x", 1))]
    loop = "while", ("<=", "x", 3), ("<=", "x", 4), body
    branch = "if", ("<=", "y", 0), [loop], []
    assert len(weakest([loop, branch, loop], ("==", "x", 4))[1]) == 6


def test_the_sum_is_proved_with_a_good_invariant_only():
    good = "and", SO_FAR, ("<=", "i", "n")
    assert counterexample(("<=", 0, "n"), summing(good), TWICE, SUMS) is None
    # Without a start, n = -2 breaks it: the invariant does not hold at the beginning.
    assert counterexample(("==", 0, 0), summing(good), TWICE, SUMS)["n"] < 0
    # Without i <= n, the loop could end with an i that is too large.
    found = counterexample(("<=", 0, "n"), summing(SO_FAR), TWICE, SUMS)
    assert value(SO_FAR, found) and found["n"] < found["i"]
    # A round breaks this one.
    weak = "<=", "s", 3
    assert counterexample(("<=", 0, "n"), summing(weak), ("<=", "s", 3), SUMS)["s"] <= 3


def test_a_loop_inside_a_loop_and_in_a_branch():
    # k = 0; while not m <= k: k += 1; p += 1   inside   while not n <= i: ...
    inner_keeps = "and", ("==", "p", ("+", ("*", "i", "m"), "k")), ("<=", "k", "m")
    outer_keeps = "and", ("==", "p", ("*", "i", "m")), ("<=", "i", "n")
    count = [("set", "k", ("+", "k", 1)), ("set", "p", ("+", "p", 1))]
    inner = "while", ("not", ("<=", "m", "k")), inner_keeps, count
    body = [("set", "k", 0), inner, ("set", "i", ("+", "i", 1))]
    outer = "while", ("not", ("<=", "n", "i")), outer_keeps, body
    program = [("set", "p", 0), ("set", "i", 0), outer]
    start = "and", ("<=", 0, "n"), ("<=", 0, "m")
    goal = "==", "p", ("*", "n", "m")
    # The inner invariant says nothing about i <= n and 0 <= m. So the proof fails,
    r = {"n": range(3), "m": range(-1, 3), "i": range(-1, 4), "k": range(-1, 4)}
    states = all_states(**r, p=range(-1, 8))
    assert len(weakest([("if", start, program, [])], goal)[1]) == 4
    assert counterexample(start, program, goal, states) is not None
    # and with these two added on both levels it succeeds.
    outer_keeps = "and", outer_keeps, ("<=", 0, "m")
    inner_keeps = "and", inner_keeps, ("not", ("<=", "n", "i"))
    inner_keeps = "and", inner_keeps, ("<=", 0, "m")
    inner = "while", ("not", ("<=", "m", "k")), inner_keeps, count
    body[1] = inner
    program[2] = "while", ("not", ("<=", "n", "i")), outer_keeps, body
    assert counterexample(start, program, goal, states) is None


def test_the_first_state_is_returned_and_nothing_is_changed():
    program = [("if", ("<=", "x", 0), [("set", "x", 1)], [("assert", ("==", 0, 0))])]
    before = copy.deepcopy(program)
    states = iter([{"x": 1}, {"x": 4}, {"x": 5}])
    goal = "<=", "x", 3
    assert counterexample(("==", 0, 0), program, goal, states) == {"x": 4}
    assert next(states) == {"x": 5} and program == before
