import random

import pytest

from _load import load_solution

mod = load_solution(__file__)
parse, brackets, value = mod.parse, mod.brackets, mod.value

ROWS = [["||"], ["&&"], ["|"], ["^"], ["&"], ["==", "!="], ["<", "<=", ">", ">="]]
ROWS += [["<<", ">>"], ["+", "-"], ["*", "/", "%"]]


def shown(text):
    return brackets(parse(text))


def result(text, **names):
    return value(parse(text), names)


def random_expression(rng, row=0):
    """A text and its tree, made by the grammar: a row is a chain of the row below."""
    if row == len(ROWS):
        kind = rng.random()
        if kind < 0.15:
            text, tree = random_expression(rng, row)
            sign = rng.choice("-!~")
            return f"{sign} {text}", (sign, tree)
        if kind < 0.2:
            text, tree = random_expression(rng, 0)
            return f"({text})", tree
        n = rng.randint(0, 9)
        return (str(n), n) if kind < 0.6 else ("abc"[n % 3],) * 2
    text, tree = random_expression(rng, row + 1)
    while rng.random() < 0.15:
        sign = rng.choice(ROWS[row])
        more, right = random_expression(rng, row + 1)
        text, tree = f"{text} {sign} {more}", (sign, tree, right)
    return text, tree


def test_the_smallest_expressions():
    assert parse("42") == 42 and parse("count") == "count" and parse("(x)") == "x"
    assert parse("a+1") == ("+", "a", 1) and parse("-a") == ("-", "a")


def test_times_binds_more_tightly_than_plus():
    assert parse("1 + 2 * 3") == ("+", 1, ("*", 2, 3))
    assert parse("1 * 2 + 3") == ("+", ("*", 1, 2), 3)
    assert parse("(1 + 2) * 3") == ("*", ("+", 1, 2), 3)


def test_equal_operators_go_from_left_to_right():
    assert shown("10 - 4 - 3") == "((10 - 4) - 3)" and result("10 - 4 - 3") == 3
    assert shown("2 * 3 % 4 / 5") == "(((2 * 3) % 4) / 5)"
    assert shown("a < b < c") == "((a < b) < c)"


def test_bits_bind_less_than_comparisons():
    assert shown("a & 1 == 0") == "(a & (1 == 0))"
    assert shown("a == b ^ c | d & e") == "(((a == b) ^ c) | (d & e))"
    assert shown("1 << 2 + 3") == "(1 << (2 + 3))"
    assert shown("a || b && c | d") == "(a || (b && (c | d)))"


def test_operators_in_front_bind_most_tightly():
    assert shown("-a * b") == "((-a) * b)" and shown("!a == b") == "((!a) == b)"
    assert shown("- -a - -1") == "((-(-a)) - (-1))" and shown("~(a|b)") == "(~(a | b))"


def test_division_cuts_off_toward_zero():
    pairs = [(7, 2), (-7, 2), (7, -2), (-7, -2), (6, -3)]
    assert [result("a / b", a=a, b=b) for a, b in pairs] == [3, -3, -3, 3, -2]
    assert [result("a % b", a=a, b=b) for a, b in pairs] == [1, -1, 1, -1, 0]


def test_a_comparison_gives_1_or_0():
    results = [result("3 > 2"), result("3 > 2 > 1"), result("!5"), result("!!5")]
    assert results == [1, 0, 0, 1] and all(type(r) is int for r in results)
    assert result("4 && 2") == 1 and result("4 & 2") == 0 and result("0 || 6") == 1
    assert result("0 || 0") == 0 and result("4 && 0") == 0


def test_the_right_side_is_left_alone_when_the_left_one_decides():
    assert result("n != 0 && 10 / n > 2", n=0) == 0
    assert result("n == 0 || 10 / n > 2", n=0) == 1
    assert result("n != 0 && 10 / n > 2", n=4) == 0
    assert result("n != 0 && 10 / n > 2", n=3) == 1
    with pytest.raises(ZeroDivisionError):
        result("n != 0 & 10 / n > 2", n=0)


def test_values_that_a_real_compiler_gave():
    names = {"a": 7, "b": 5, "c": 3}
    table = {
        "a & 1 == 0": 0,
        "(a & 1) == 0": 0,
        "a & 4 != 0": 1,
        "a - b << 1 + c": 32,
        "a ^ b | c & 1": 3,
        "~a % c": -2,
        "-a / 2 * 2 - a % 2": -7,
        "a > b == b > c": 1,
        "a | 8 && !b": 0,
        "a >> 1 > c >> 1": 1,
    }
    assert {t: value(parse(t), names) for t in table} == table


def test_random_expressions_from_the_grammar():
    rng = random.Random(3)
    for _ in range(500):
        text, tree = random_expression(rng)
        assert parse(text) == parse(text.replace(" ", "")) == tree, text
        assert parse(brackets(tree)) == tree
