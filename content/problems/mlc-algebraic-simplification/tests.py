import random

from _load import load_solution

simplify = load_solution(__file__).simplify


def value(e, given):
    if isinstance(e, tuple):
        a, b = value(e[1], given), value(e[2], given)
        return {"+": a + b, "-": a - b, "*": a * b}[e[0]]
    return given[e] if isinstance(e, str) else e


def size(e):
    return 1 + size(e[1]) + size(e[2]) if isinstance(e, tuple) else 1


def some(rng, depth):
    if depth == 0 or rng.random() < 0.2:
        return rng.choice([0, 0, 1, 1, 2, -3, "x", "y", "z"])
    return (rng.choice("+-*"), some(rng, depth - 1), some(rng, depth - 1))


def test_a_number_and_a_name_stay():
    assert simplify(7) == 7 and simplify("x") == "x"


def test_numbers_are_computed():
    assert simplify(("+", 2, 3)) == 5
    assert simplify(("-", 2, 5)) == -3
    assert simplify(("*", ("+", 1, 2), ("-", 7, 3))) == 12


def test_what_does_nothing_goes_away_on_each_side():
    for e in (
        ("+", "x", 0),
        ("+", 0, "x"),
        ("-", "x", 0),
        ("*", "x", 1),
        ("*", 1, "x"),
    ):
        assert simplify(e) == "x"


def test_what_is_always_zero_becomes_zero():
    for e in (
        ("*", "x", 0),
        ("*", 0, "x"),
        ("-", "x", "x"),
        ("-", ("+", "x", "y"), ("+", "x", "y")),
    ):
        assert simplify(e) == 0


def test_what_only_looks_alike_stays():
    for e in (
        ("-", 0, "x"),
        ("-", 1, "x"),
        ("+", "x", 1),
        ("+", 1, "x"),
        ("+", "x", "x"),
        ("*", "x", "x"),
    ):
        assert simplify(e) == e
    assert simplify(("-", ("+", "x", "y"), ("+", "y", "x"))) == (
        "-",
        ("+", "x", "y"),
        ("+", "y", "x"),
    )


def test_the_inside_makes_room_for_the_outside():
    assert simplify(("+", ("*", "x", 0), "y")) == "y"
    assert simplify(("*", "y", ("-", ("+", "x", 1), ("+", "x", 1)))) == 0
    assert simplify(("*", ("-", 3, 2), ("+", "x", ("*", 0, "y")))) == "x"


def test_random_expressions_keep_their_value():
    rng = random.Random(0)
    for _ in range(400):
        e = some(rng, 5)
        got = simplify(e)
        for _ in range(3):
            given = {name: rng.randint(-9, 9) for name in "xyz"}
            assert value(got, given) == value(e, given)
        assert size(got) <= size(e)


def test_a_second_time_changes_nothing():
    rng = random.Random(1)
    for _ in range(400):
        once = simplify(some(rng, 6))
        assert simplify(once) == once


def test_an_expression_that_is_200_deep():
    e = "x"
    for _ in range(100):
        e = ("+", ("*", 1, e), 0)
    assert simplify(e) == "x"
