import copy
import random

import pytest

from _load import load_solution

infer = load_solution(__file__).infer


def fn(first, *more):
    """int, int, bool becomes int -> (int -> bool)."""
    return ("->", first, fn(*more)) if more else first


def call(f, *arguments):
    for a in arguments:
        f = "call", f, a
    return f


NAMES = {
    "add": fn("int", "int", "int"),
    "less": fn("int", "int", "bool"),
    "pair": fn("'a", "'b", ("pair", "'a", "'b")),
    "first": fn(("pair", "'a", "'b"), "'a"),
    "empty": ("list", "'a"),
    "put": fn("'a", ("list", "'a"), ("list", "'a")),
    "head": fn(("list", "'a"), "'a"),
}


def refused(expr, names=NAMES):
    with pytest.raises(TypeError):
        infer(expr, names)
    return True


def execute(expr, cells):
    """Runs an expression. An AssertionError if a value has the wrong kind."""
    if isinstance(expr, (bool, int)):
        return expr
    if isinstance(expr, str):
        return cells[expr]
    kind, *parts = expr
    if kind == "fn":
        x, body = parts
        return lambda value: execute(body, {**cells, x: value})
    if kind == "let":
        x, value, body = parts
        return execute(body, {**cells, x: execute(value, cells)})
    if kind == "if":
        condition = execute(parts[0], cells)
        assert type(condition) is bool
        return execute(parts[1] if condition else parts[2], cells)
    f, a = (execute(p, cells) for p in parts)
    assert callable(f)
    return f(a)


def random_expr(rng, depth, scope):
    if depth == 0 or rng.random() < 0.2:
        return rng.choice([1, 2, True, *scope, *scope])
    kind = rng.choice(["fn", "let", "if", "call", "call", "call"])
    x = rng.choice(["x", "y"])
    more = [*scope, x]
    if kind == "fn":
        return kind, x, random_expr(rng, depth - 1, more)
    if kind == "let":
        value = random_expr(rng, depth - 1, scope)
        return kind, x, value, random_expr(rng, depth - 1, more)
    n = 3 if kind == "if" else 2
    return kind, *(random_expr(rng, depth - 1, scope) for _ in range(n))


def test_numbers_names_and_calls():
    assert infer(5, {}) == "int" and infer(False, {}) == "bool"
    assert infer(call("less", 1, 2), NAMES) == "bool"
    assert infer(call("add", 1), NAMES) == fn("int", "int")
    assert refused(call("add", True)) and refused(call(3, 4)) and refused("nobody")


def test_a_function_that_works_for_every_type():
    assert infer(("fn", "x", "x"), {}) == fn("'a", "'a")
    assert infer(("fn", "x", ("fn", "y", "x")), {}) == fn("'a", "'b", "'a")


def test_the_body_says_what_the_argument_is():
    assert infer(("fn", "x", call("add", "x", 1)), NAMES) == fn("int", "int")
    choose = ("fn", "c", ("fn", "x", ("if", "c", "x", 0)))
    assert infer(choose, {}) == fn("bool", "int", "int")
    assert refused(("fn", "x", ("if", "x", call("add", "x", 1), 0)))
    assert refused(("if", 1, 2, 3)) and refused(("if", True, 1, False))


def test_one_function_after_another():
    compose = ("fn", "f", ("fn", "g", ("fn", "x", call("f", call("g", "x")))))
    want = fn(fn("'a", "'b"), fn("'c", "'a"), "'c", "'b")
    assert infer(compose, {}) == want


def test_a_known_name_has_another_type_at_each_use():
    both = call("pair", call("put", 1, "empty"), call("put", True, "empty"))
    assert infer(both, NAMES) == ("pair", ("list", "int"), ("list", "bool"))
    assert infer(call("first", call("pair", "pair", 1)), NAMES) == NAMES["pair"]
    assert refused(call("put", 1, call("put", True, "empty")))


def test_a_name_of_a_let_has_another_type_at_each_use():
    body = call("pair", call("f", 1), call("f", True))
    assert infer(("let", "f", ("fn", "x", "x"), body), NAMES) == ("pair", "int", "bool")


def test_the_argument_of_a_function_has_only_one_type():
    body = call("pair", call("f", 1), call("f", True))
    assert refused(("fn", "f", body))
    assert refused(("call", ("fn", "f", body), ("fn", "x", "x")))


def test_a_let_does_not_free_what_is_fixed_outside():
    # y is x, and x has one type. So this is no function from 'a to 'b.
    assert infer(("fn", "x", ("let", "y", "x", "y")), {}) == fn("'a", "'a")
    wrong = ("fn", "x", ("let", "y", "x", call("add", "y", ("if", "y", 1, 2))))
    assert refused(wrong)
    # The same if y only contains x.
    inside = ("fn", "x", ("let", "y", ("fn", "z", "x"), call("y", 1)))
    assert infer(inside, {}) == fn("'a", "'a")
    # And if an equation from outside has tied the two together.
    body = "let", "s", ("if", True, "x", "y"), ("let", "z", "y", "z")
    tied = "fn", "x", ("fn", "y", body)
    assert infer(tied, {}) == fn("'a", "'a", "'a")


def test_a_function_that_calls_itself_with_itself_is_refused():
    assert refused(("fn", "x", ("call", "x", "x")))
    # As the name of a let, it is fine: the two uses have different types.
    ident = ("let", "i", ("fn", "x", "x"), ("call", "i", "i"))
    assert infer(ident, {}) == fn("'a", "'a")


def test_a_value_is_checked_even_if_nobody_uses_it():
    assert refused(("let", "x", call("add", 1, True), 5))
    assert infer(("let", "x", 1, ("let", "x", True, "x")), {}) == "bool"


def test_types_grow_twice_as_large_with_each_line():
    expr = "d5"
    for i in reversed(range(6)):
        value = call("pair", f"d{i - 1}", f"d{i - 1}") if i else ("fn", "x", "x")
        expr = "let", f"d{i}", value, expr
    # 32 functions, each of which has a variable of its own.
    # The names go on after z, so only the number of different ones counts.
    text = str(infer(expr, {"pair": NAMES["pair"]}))
    assert text.count("->") == 32 and text.count("pair") == 31


def test_what_has_a_type_runs_without_a_wrong_value():
    rng = random.Random(0)
    good = 0
    cells = {
        "less": lambda a: lambda b: number(a) < number(b),
        "add": lambda a: lambda b: number(a) + number(b),
    }

    def number(x):
        assert type(x) is int
        return x

    known = {name: NAMES[name] for name in cells}
    for _ in range(6000):
        expr = random_expr(rng, 4, list(cells))
        try:
            found = infer(expr, known)
        except TypeError:
            continue
        value = execute(expr, cells)
        if isinstance(found, str) and not found.startswith("'"):
            assert type(value).__name__ == found, expr
            good += 1
        elif isinstance(found, tuple):
            assert callable(value)
    assert good > 500


def test_the_names_and_the_expression_stay_as_they_are():
    names, expr = {"i": fn("'a", "'a")}, ("let", "i", ("fn", "x", 1), call("i", 2))
    before = copy.deepcopy((names, expr))
    assert infer(expr, names) == "int" and (names, expr) == before
