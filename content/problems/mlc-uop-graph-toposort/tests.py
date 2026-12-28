import random

from _load import load_solution

_module = load_solution(__file__)
to_program = _module.to_program
run = _module.run


def value(e, given):
    if isinstance(e, tuple):
        a, b = value(e[1], given), value(e[2], given)
        return {"+": a + b, "-": a - b, "*": a * b}[e[0]]
    return given[e] if isinstance(e, str) else e


def pieces(e):
    return {e} | (pieces(e[1]) | pieces(e[2]) if isinstance(e, tuple) else set())


def some(rng, depth):
    if depth == 0 or rng.random() < 0.2:
        return rng.choice([0, 1, 2, "x", "y"])
    return (rng.choice("+-*"), some(rng, depth - 1), some(rng, depth - 1))


def test_a_single_name_and_a_single_number():
    assert to_program("x") == [("load", "x")]
    assert to_program(3) == [("const", 3)]


def test_left_before_right_before_the_operation():
    assert to_program(("-", ("*", "x", 2), "y")) == [
        ("load", "x"),
        ("const", 2),
        ("*", 0, 1),
        ("load", "y"),
        ("-", 2, 3),
    ]


def test_a_variable_is_loaded_once():
    assert to_program(("*", "x", "x")) == [("load", "x"), ("*", 0, 0)]


def test_a_sum_that_stands_on_both_sides_is_computed_once():
    e = ("*", ("+", "x", 1), ("-", ("+", "x", 1), "x"))
    assert to_program(e) == [
        ("load", "x"),
        ("const", 1),
        ("+", 0, 1),
        ("-", 2, 0),
        ("*", 2, 3),
    ]


def test_another_order_is_other_work():
    assert len(to_program(("*", ("-", "x", "y"), ("-", "y", "x")))) == 5
    assert len(to_program(("*", ("+", "x", "y"), ("+", "y", "x")))) == 5


def test_running_a_program_that_was_written_by_hand():
    program = [("load", "x"), ("const", 10), ("-", 1, 0), ("*", 2, 2)]
    assert run(program, {"x": 7, "unused": 1}) == 9
    assert run([("const", 4)], {}) == 4


def test_a_number_is_not_the_number_of_an_instruction():
    # The constant 0 is instruction 1 here, and x is instruction 0.
    program = to_program(("-", "x", 0))
    assert program == [("load", "x"), ("const", 0), ("-", 0, 1)]
    assert run(program, {"x": 5}) == 5


def test_random_expressions_give_short_programs_with_the_right_value():
    rng = random.Random(0)
    for _ in range(200):
        e = some(rng, 6)
        program = to_program(e)
        assert len(program) == len(set(program)) == len(pieces(e))
        assert all(max(p[1:]) < i for i, p in enumerate(program) if p[0] in "+-*")
        given = {"x": rng.randint(-9, 9), "y": rng.randint(-9, 9)}
        assert run(program, given) == value(e, given)


def test_two_calls_do_not_share_anything():
    assert to_program(("+", "x", "y")) == to_program(("+", "x", "y"))
