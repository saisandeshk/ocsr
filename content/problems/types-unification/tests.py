import copy
import itertools
import random

import pytest

from _load import load_solution

mod = load_solution(__file__)
replace, unify = mod.replace, mod.unify


def fn(a, b):
    return "->", a, b


def names_in(t):
    if isinstance(t, tuple):
        return set().union(*map(names_in, t[1:]))
    return {t} if t.startswith("'") else set()


def solves(found, equations):
    """Both sides become the same, and nothing that was replaced is left."""
    left = set().union(*map(names_in, found.values()))
    return not left & set(found) and all(
        replace(a, found) == replace(b, found) for a, b in equations
    )


def random_type(rng, depth):
    if depth == 0 or rng.random() < 0.3:
        return rng.choice(["'a", "'b", "'c", "'d", "int", "bool"])
    if rng.random() < 0.3:
        return "list", random_type(rng, depth - 1)
    return "->", random_type(rng, depth - 1), random_type(rng, depth - 1)


def loosen(rng, t, s):
    """A type without variables, with some parts replaced by variables that s gives
    the same value."""
    names = [v for v in s if s[v] == t]
    if names and rng.random() < 0.6:
        return rng.choice(names)
    if isinstance(t, str):
        return t
    return t[0], *(loosen(rng, part, s) for part in t[1:])


def refused(*equations):
    with pytest.raises(TypeError):
        unify(list(equations))
    return True


def test_every_variable_is_replaced_once():
    t = fn("'a", ("pair", "'b", "'a"))
    assert replace(t, {"'a": "int"}) == fn("int", ("pair", "'b", "int"))
    # What is put in is not looked at again.
    assert replace(t, {"'a": "'b", "'b": "'a"}) == fn("'b", ("pair", "'a", "'b"))
    assert replace("int", {"'a": "bool"}) == "int" and replace("'c", {}) == "'c"


def test_a_variable_on_either_side_gets_the_type():
    assert unify([("'a", "int")]) == {"'a": "int"}
    assert unify([(("list", "int"), "'a")]) == {"'a": ("list", "int")}


def test_nothing_to_do_gives_an_empty_answer():
    assert unify([]) == {} and unify([("int", "int")]) == {}
    assert unify([("'a", "'a")]) == {} and unify([(fn("'a", "int"),) * 2]) == {}


def test_types_are_taken_apart():
    a = fn("'a", fn("bool", "'a"))
    b = fn("int", fn("'b", "'c"))
    assert unify([(a, b)]) == {"'a": "int", "'b": "bool", "'c": "int"}


def test_what_differs_can_never_be_made_equal():
    assert refused(("int", "bool")) and refused(("int", ("list", "int")))
    assert refused((fn("int", "int"), ("list", "int")))
    assert refused((fn("int", "int"), ("pair", "int", "int")))
    assert refused((("tuple", "int"), ("tuple", "int", "int")))
    assert refused(("'a", "int"), ("'a", "bool"))
    assert refused(("'a", "'b"), ("'b", "int"), ("'a", ("list", "int")))


def test_no_type_contains_itself():
    assert refused(("'a", ("list", "'a")))
    assert refused((("list", ("list", "'a")), "'a"))
    assert refused(("'a", ("list", "'b")), ("'b", ("list", "'a")))


def test_the_answers_hold_no_variable_that_was_replaced():
    equations = [("'a", ("list", "'b")), ("'b", ("list", "'c")), ("'c", "int")]
    want = {
        "'c": "int",
        "'b": ("list", "int"),
        "'a": ("list", ("list", "int")),
    }
    for some in itertools.permutations(equations):
        assert unify(list(some)) == want


def test_two_equal_variables_leave_one_open():
    found = unify([(fn("'a", "'b"), fn("'b", "'a"))])
    assert found in ({"'a": "'b"}, {"'b": "'a"})


def test_the_answer_says_no_more_than_it_has_to():
    # Any other solution s is a special case: s(found(v)) == s(v) for each variable v.
    rng = random.Random(0)
    names, tried = ["'a", "'b", "'c", "'d"], 0
    small = ["int", "bool", ("list", "int"), fn("int", "bool"), fn("int", "int")]
    for _ in range(500):
        s = {v: rng.choice(small) for v in names}
        whole = replace(random_type(rng, 3), s)
        pair = loosen(rng, whole, s), loosen(rng, whole, s)
        found = unify([pair])
        assert solves(found, [pair]) and set(found) <= names_in(("", *pair))
        assert all(replace(replace(v, found), s) == s[v] for v in names)
        tried += pair[0] != pair[1]
    assert tried > 100


def test_random_equations_are_solved_or_have_no_solution():
    rng = random.Random(1)
    small = ["int", "bool", ("list", "int"), fn("int", "int"), fn("bool", "int")]
    solved = 0
    for _ in range(500):
        equations = [(random_type(rng, 2), random_type(rng, 2)) for _ in range(2)]
        before = copy.deepcopy(equations)
        try:
            found = unify(equations)
        except TypeError:
            for values in itertools.product(small, repeat=4):
                s = dict(zip(["'a", "'b", "'c", "'d"], values))
                assert any(replace(a, s) != replace(b, s) for a, b in equations)
        else:
            assert solves(found, equations)
            solved += 1
        assert equations == before
    assert 50 < solved < 450
