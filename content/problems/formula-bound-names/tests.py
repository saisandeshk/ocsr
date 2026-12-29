import random

import pytest

from _load import load_solution

mod = load_solution(__file__)
value, free = mod.value, mod.free


def written(f):
    """The formula as a line of Python."""
    if not isinstance(f, tuple):
        return str(f)
    if f[0] == "sum":
        _, i, low, high, body = f
        return (f"sum((lambda {i}: {written(body)})(at) "
                f"for at in range({written(low)}, {written(high)} + 1))")
    return f"({written(f[1])} {f[0]} {written(f[2])})"


def random_formula(rng, depth):
    if depth == 0 or rng.random() < 0.15:
        return rng.choice([rng.randint(-2, 4), *"abc"])
    kind = rng.choice(["+", "*", "sum", "sum"])
    if kind == "sum":
        low, high = (random_formula(rng, 0) for _ in range(2))
        return ("sum", rng.choice("abc"), low, high, random_formula(rng, depth - 1))
    return (kind, *(random_formula(rng, depth - 1) for _ in range(2)))


def test_numbers_names_and_operations():
    f = ("+", 2, ("*", "x", "y"))
    assert value(f, {"x": 3, "y": 4}) == 14 and free(f) == {"x", "y"}
    assert value(5, {}) == 5 and free(5) == set() and free("x") == {"x"}


def test_a_sum_includes_both_ends():
    f = ("sum", "i", 3, "n", ("*", "i", "i"))
    assert value(f, {"n": 5}) == 9 + 16 + 25 and value(f, {"n": 3}) == 9
    assert free(f) == {"n"}


def test_an_empty_sum_is_zero():
    f = ("sum", "i", 1, "n", ("+", "i", 100))
    assert value(f, {"n": 0}) == 0 and value(f, {"n": -7}) == 0


def test_an_inner_sum_sees_the_outer_counter():
    f = ("sum", "i", 1, "n", ("sum", "j", 1, "i", ("*", "i", "j")))
    want = sum(i * j for i in range(1, 7) for j in range(1, i + 1))
    assert value(f, {"n": 6}) == want and free(f) == {"n"}


def test_a_name_means_again_what_it_did_after_the_sum():
    f = ("+", ("sum", "i", 1, 3, "i"), "i")
    known = {"i": 100}
    assert value(f, known) == 106 and known == {"i": 100}
    assert value(("+", "i", ("sum", "i", 1, 3, "i")), known) == 106
    assert free(f) == {"i"}


def test_the_bounds_do_not_see_the_counter():
    f = ("sum", "i", "i", ("+", "i", 2), "i")
    assert free(f) == {"i"} and value(f, {"i": 10}) == 10 + 11 + 12
    assert free(("sum", "i", 1, 3, "i")) == set()


def test_a_name_without_a_value_is_an_error():
    with pytest.raises(KeyError):
        value(("*", "x", 0), {"y": 1})
    # A counter is not known any more behind its sum.
    with pytest.raises(KeyError):
        value(("+", ("sum", "i", 1, 3, "i"), "i"), {})


def test_random_formulas_agree_with_python():
    rng = random.Random(1)
    for _ in range(300):
        f = random_formula(rng, 3)
        known = {name: rng.randint(-1, 4) for name in "abc"}
        assert value(f, known) == eval(written(f), dict(known)), f


def test_only_the_free_names_matter():
    rng = random.Random(2)
    changed = 0
    for _ in range(300):
        f = random_formula(rng, 3)
        known = {name: rng.randint(0, 4) for name in "abc"}
        needed = {name: v for name, v in known.items() if name in free(f)}
        assert value(f, needed) == value(f, known)
        for name in free(f):
            more = {**known, name: known[name] + 1}
            changed += value(f, more) != value(f, known)
    assert changed > 100
