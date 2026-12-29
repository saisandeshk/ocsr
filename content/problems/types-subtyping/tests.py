import copy
import itertools

from _load import load_solution

mod = load_solution(__file__)
is_subtype, join, meet = mod.is_subtype, mod.join, mod.meet

BASE = ["never", "int", "float", "str", "any"]
SMALL = [
    *BASE,
    *[("list", t) for t in BASE],
    *[("->", s, t) for s in ("never", "int", "float", "any") for t in ("int", "any")],
    {},
    *[{"x": t} for t in BASE],
    {"y": "int"},
    {"x": "int", "y": "int"},
    {"x": "float", "y": "str"},
    {"x": ("->", "int", "int")},
]


def fn(argument, result):
    return "->", argument, result


def test_the_plain_types_and_their_order():
    order = {(a, b) for a in BASE for b in BASE if is_subtype(a, b)}
    assert order == (
        {(t, t) for t in BASE}
        | {("never", t) for t in BASE}
        | {(t, "any") for t in BASE}
        | {("int", "float")}
    )


def test_a_record_may_have_more_than_is_asked_for():
    point, named = {"x": "int", "y": "int"}, {"x": "int", "y": "int", "name": "str"}
    assert is_subtype(named, point) and not is_subtype(point, named)
    assert is_subtype(point, {"x": "float"}) and not is_subtype({"x": "float"}, point)
    assert is_subtype(point, {}) and not is_subtype({}, point)


def test_the_result_of_a_function_may_be_more_exact():
    assert is_subtype(fn("str", "int"), fn("str", "float"))
    assert not is_subtype(fn("str", "float"), fn("str", "int"))


def test_the_argument_of_a_function_may_be_more_general():
    assert is_subtype(fn("float", "str"), fn("int", "str"))
    assert not is_subtype(fn("int", "str"), fn("float", "str"))
    assert is_subtype(fn("any", "never"), fn("never", "any"))


def test_the_direction_turns_around_twice():
    # A function that gets a function that gets a number.
    exact, general = fn(fn("int", "str"), "str"), fn(fn("float", "str"), "str")
    assert is_subtype(exact, general) and not is_subtype(general, exact)


def test_a_list_that_can_be_changed_has_to_match_exactly():
    assert is_subtype(("list", "int"), ("list", "int"))
    assert not is_subtype(("list", "int"), ("list", "float"))
    assert not is_subtype(("list", "float"), ("list", "int"))
    assert is_subtype(("list", "int"), "any") and is_subtype("never", ("list", "int"))


def test_types_of_different_kinds_have_nothing_in_common():
    kinds = ["str", ("list", "str"), fn("str", "str"), {"x": "str"}]
    for a, b in itertools.permutations(kinds, 2):
        assert not is_subtype(a, b)
        assert join(a, b) == "any" and meet(a, b) == "never"


def test_records_keep_common_fields_or_all_of_them():
    a = {"x": "int", "name": "str", "r": "int"}
    b = {"x": "float", "y": "int", "r": "str"}
    assert join(a, b) == {"x": "float", "r": "any"}
    want = {"x": "int", "name": "str", "y": "int", "r": "never"}
    assert meet(a, b) == want


def test_two_functions_need_what_both_can_take():
    f = fn({"x": "int"}, {"a": "int", "b": "str"})
    g = fn({"y": "int"}, {"a": "float"})
    assert join(f, g) == fn({"x": "int", "y": "int"}, {"a": "float"})
    assert meet(f, g) == fn({}, {"a": "int", "b": "str"})


def test_the_order_is_one_for_all_small_types():
    below = [[is_subtype(a, b) for b in SMALL] for a in SMALL]
    n = range(len(SMALL))
    for i, j in itertools.product(n, n):
        assert below[i][i]
        if i != j:
            assert not (below[i][j] and below[j][i])
        if below[i][j]:
            assert all(below[i][k] for k in n if below[j][k])


def test_no_type_lies_between_two_types_and_their_join():
    for a, b in itertools.product(SMALL, SMALL):
        up, down = join(a, b), meet(a, b)
        assert is_subtype(a, up) and is_subtype(b, up)
        assert is_subtype(down, a) and is_subtype(down, b)
        for c in SMALL:
            if is_subtype(a, c) and is_subtype(b, c):
                assert is_subtype(up, c)
            if is_subtype(c, a) and is_subtype(c, b):
                assert is_subtype(c, down)


def test_the_types_stay_as_they_are():
    a, b = {"x": {"p": "int"}}, {"x": {"q": "int"}, "y": "str"}
    before = copy.deepcopy((a, b))
    assert meet(a, b) == {"x": {"p": "int", "q": "int"}, "y": "str"}
    assert join(a, b) == {"x": {}} and (a, b) == before
