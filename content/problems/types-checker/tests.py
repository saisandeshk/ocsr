import random

import pytest

from _load import load_solution

type_of = load_solution(__file__).type_of

INC = ("->", "int", "int")


class Stuck(Exception):
    """The program does something that has no meaning."""


def execute(expr, cells):
    """Runs an expression without looking at types. Stuck if an operation gets a value
    that it cannot work with."""
    if isinstance(expr, (bool, int)):
        return expr
    if isinstance(expr, str):
        if expr not in cells:
            raise Stuck
        return cells[expr]
    kind, *parts = expr
    if kind in ("+", "<"):
        a, b = (execute(p, cells) for p in parts)
        if type(a) is not int or type(b) is not int:
            raise Stuck
        return a + b if kind == "+" else a < b
    if kind == "if":
        condition = execute(parts[0], cells)
        if type(condition) is not bool:
            raise Stuck
        return execute(parts[1] if condition else parts[2], cells)
    if kind == "fn":
        x, _, body = parts
        return lambda value: execute(body, {**cells, x: value})
    if kind == "let":
        x, value, body = parts
        return execute(body, {**cells, x: execute(value, cells)})
    function, argument = (execute(p, cells) for p in parts)
    if not callable(function):
        raise Stuck
    return function(argument)


def random_expr(rng, depth):
    if depth == 0 or rng.random() < 0.2:
        return rng.choice([0, 3, True, False, "x", "y"])
    kind = rng.choice(["+", "<", "if", "fn", "let", "call"])
    parts = [random_expr(rng, depth - 1) for _ in range(3)]
    if kind == "if":
        return "if", *parts
    if kind == "fn":
        return "fn", rng.choice("xy"), rng.choice(["int", "bool", INC]), parts[0]
    if kind == "let":
        return "let", rng.choice("xy"), *parts[:2]
    return kind, *parts[:2]


def refused(expr, names=None):
    with pytest.raises(TypeError):
        type_of(expr, names or {})
    return True


def test_numbers_and_truth_values_differ():
    assert type_of(3, {}) == "int" and type_of(-1, {}) == "int"
    assert type_of(True, {}) == "bool" and type_of(False, {}) == "bool"


def test_an_operation_asks_for_whole_numbers():
    assert type_of(("+", 1, ("+", 2, 3)), {}) == "int"
    assert type_of(("<", 1, 2), {}) == "bool"
    assert refused(("+", 1, True)) and refused(("<", False, 2))
    assert refused(("+", ("<", 1, 2), 1))


def test_a_name_has_the_type_that_was_given():
    assert type_of("f", {"f": INC, "x": "bool"}) == INC
    assert refused("x") and refused(("+", 1, "x"), {"y": "int"})


def test_both_branches_have_the_same_type():
    assert type_of(("if", True, 1, 2), {}) == "int"
    assert type_of(("if", ("<", 1, 2), "f", "f"), {"f": INC}) == INC
    assert refused(("if", 1, 2, 3))
    assert refused(("if", True, 1, False))


def test_a_function_goes_from_its_argument_to_its_result():
    assert type_of(("fn", "x", "int", ("<", "x", 5)), {}) == ("->", "int", "bool")
    add = ("fn", "x", "int", ("fn", "y", "int", ("+", "x", "y")))
    assert type_of(add, {}) == ("->", "int", INC)
    assert refused(("fn", "x", "bool", ("+", "x", 1)))


def test_a_call_needs_a_function_and_its_argument():
    assert type_of(("call", "f", 3), {"f": ("->", "int", "bool")}) == "bool"
    assert type_of(("call", "f", 3), {"f": ("->", "int", INC)}) == INC
    assert refused(("call", "f", True), {"f": INC})
    assert refused(("call", 3, 4))
    assert refused(("call", "f", "f"), {"f": INC})


def test_a_function_that_takes_a_function():
    twice = ("fn", "f", INC, ("fn", "x", "int", ("call", "f", ("call", "f", "x"))))
    assert type_of(twice, {}) == ("->", INC, INC)
    assert type_of(("call", twice, ("fn", "n", "int", ("+", "n", 1))), {}) == INC
    assert refused(("call", twice, 1))


def test_an_inner_name_hides_the_outer_one_and_ends():
    names = {"x": "int"}
    assert type_of(("let", "x", True, "x"), names) == "bool"
    assert type_of(("+", ("let", "x", 1, "x"), "x"), names) == "int"
    # The value of a let does not see the new name yet.
    assert type_of(("let", "x", ("<", "x", 1), "x"), names) == "bool"
    assert refused(("+", ("let", "y", 1, "y"), "y"))
    assert names == {"x": "int"}


def test_a_mistake_counts_even_where_no_run_gets_to():
    assert refused(("if", True, 1, ("+", 1, True)))
    assert refused(("let", "x", ("+", 1, True), 5))
    assert refused(("fn", "x", "int", ("call", "x", 1)))


def test_what_has_a_type_never_gets_stuck():
    rng = random.Random(0)
    accepted = needless = 0
    for _ in range(20_000):
        expr = random_expr(rng, 3)
        try:
            found = type_of(expr, {})
        except TypeError:
            found = None
        try:
            value = execute(expr, {})
        except Stuck:
            assert found is None, expr
            continue
        accepted += found is not None
        needless += found is None
        if found in ("int", "bool"):
            assert type(value).__name__ == found
        elif found:
            assert callable(value)
    assert accepted > 1000 and needless > 100
