import random

from _load import load_solution

mod = load_solution(__file__)
derivative, size = mod.derivative, mod.size


def value(e, x, y):
    if isinstance(e, tuple):
        a, b = value(e[1], x, y), value(e[2], x, y)
        return a + b if e[0] == "+" else a * b
    return {"x": x, "y": y}.get(e, e)


def some(rng, depth):
    if depth == 0 or rng.random() < 0.2:
        return rng.choice(["x", "y", rng.randint(2, 5)])
    return (rng.choice("+*"), some(rng, depth - 1), some(rng, depth - 1))


def parts(e):
    if isinstance(e, tuple):
        yield e
        yield from parts(e[1])
        yield from parts(e[2])


def test_the_shortest_expressions():
    assert (
        derivative("x", "x") == 1
        and derivative("y", "x") == 0
        and derivative(7, "x") == 0
    )


def test_sums_and_products_by_their_rules():
    assert derivative(("+", "x", "y"), "x") == 1
    assert derivative(("*", "x", "y"), "x") == "y"
    assert derivative(("*", "x", "x"), "x") == ("+", "x", "x")
    both = ("+", ("*", "x", "x"), ("*", "x", "y"))
    assert derivative(both, "x") == ("+", ("+", "x", "x"), "y")


def test_the_product_rule_keeps_its_order():
    a, b = ("+", ("*", "x", "x"), "y"), ("*", 3, "x")
    assert derivative(("*", a, b), "x") == ("+", ("*", ("+", "x", "x"), b), ("*", a, 3))


def test_what_does_not_depend_on_the_variable_is_gone():
    assert derivative(("*", ("*", "y", 4), "y"), "x") == 0
    assert derivative(("+", ("*", "y", "y"), ("*", 2, "x")), "x") == 2


def test_zeros_and_ones_never_stand_in_a_result():
    rng = random.Random(0)
    for _ in range(200):
        for part in parts(derivative(some(rng, 5), "x")):
            assert 0 not in part[1:] and not (part[0] == "*" and 1 in part[1:])


def slope(e, x, y):
    """The value and its slope by x, carried through every operation."""
    if not isinstance(e, tuple):
        return {"x": (x, 1), "y": (y, 0)}.get(e, (e, 0))
    (a, da), (b, db) = slope(e[1], x, y), slope(e[2], x, y)
    return (a + b, da + db) if e[0] == "+" else (a * b, da * b + a * db)


def test_the_slope_is_right():
    rng = random.Random(1)
    for _ in range(200):
        e = some(rng, 4)
        assert value(derivative(e, "x"), 3, 2) == slope(e, 3, 2)[1]


def test_operations_are_counted_written_out_and_once():
    s = ("*", "x", "x")
    assert size("x") == (0, 0) and size(5) == (0, 0) and size(s) == (1, 1)
    assert size(("+", s, s)) == (3, 2) and size(("+", s, ("*", s, "x"))) == (4, 3)


def test_equal_parts_count_as_one_wherever_they_come_from():
    assert size(("+", ("*", 2, "x"), ("*", ("*", 2, "x"), "y"))) == (4, 3)
    assert size(("+", ("*", "x", "y"), ("*", "y", "x"))) == (3, 3)


def test_the_derivative_swells_only_on_paper():
    f = "x"
    for _ in range(9):
        f = ("+", ("*", f, f), "x")
    written, different = size(derivative(f, "x"))
    assert written > 8000 and different <= 3 * size(f)[1]
