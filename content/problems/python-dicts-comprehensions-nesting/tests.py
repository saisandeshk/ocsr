import copy
import random

from _load import load_solution

mod = load_solution(__file__)
apply, difference = mod.apply, mod.difference


def nested(rng, depth=3):
    """A random dictionary with dictionaries in it."""
    kinds = [
        lambda: rng.randrange(3),
        lambda: rng.choice("ab"),
        lambda: [rng.randrange(2)],
        lambda: {},
    ]
    if depth:
        kinds += [lambda: nested(rng, depth - 1)] * 3
    return {key: rng.choice(kinds)() for key in rng.sample("uvwxyz", rng.randrange(5))}


def test_a_value_is_replaced_and_a_new_one_added():
    assert apply({"a": 1, "b": 2}, {"b": 3, "c": 4}) == {"a": 1, "b": 3, "c": 4}


def test_the_other_settings_inside_stay():
    old = {"net": {"size": 8, "drop": 0.1, "act": {"kind": "relu", "slope": 0}}}
    assert apply(old, {"net": {"act": {"slope": 1}}}) == {
        "net": {"size": 8, "drop": 0.1, "act": {"kind": "relu", "slope": 1}}
    }


def test_none_removes_a_key():
    assert apply(
        {"a": 1, "b": {"c": 2, "d": 3}}, {"a": None, "b": {"c": None}, "x": None}
    ) == {"b": {"d": 3}}


def test_values_that_count_as_false_are_values():
    assert apply({"a": 1, "b": 2, "c": 3}, {"a": 0, "b": "", "c": False}) == {
        "a": 0,
        "b": "",
        "c": False,
    }


def test_a_dictionary_in_the_place_of_a_value():
    assert apply({"a": 5}, {"a": {"b": 1}}) == {"a": {"b": 1}} and apply(
        {"a": {"b": 1}}, {"a": 5}
    ) == {"a": 5}
    assert apply({}, {"a": {"b": None, "c": {"d": None}}}) == {"a": {"c": {}}}


def test_lists_are_replaced_as_a_whole():
    assert apply({"layers": [1, 2, 3]}, {"layers": [4]}) == {"layers": [4]}
    assert difference({"layers": [1, 2]}, {"layers": [1, 3]}) == {"layers": [1, 3]}


def test_the_difference_holds_only_what_has_changed():
    before = {"a": 1, "b": {"c": 2, "d": 3}, "e": {"f": 4}}
    after = {"a": 1, "b": {"c": 2, "d": 9}, "e": {"f": 4}, "g": 0}
    assert difference(before, after) == {"b": {"d": 9}, "g": 0}
    assert difference(before, copy.deepcopy(before)) == {} and difference(
        {"a": 1}, {}
    ) == {"a": None}


def test_before_plus_the_difference_is_after():
    rng = random.Random(0)
    for _ in range(500):
        before, after = nested(rng), nested(rng)
        assert apply(before, difference(before, after)) == after


def test_nothing_that_came_in_is_changed():
    settings, patch = (
        {"a": {"b": {"c": 1, "d": 2}}, "e": 1},
        {"a": {"b": {"c": None, "x": 1}}, "e": None},
    )
    after = {"a": {"b": {"c": 5}}}
    copies = copy.deepcopy((settings, patch, after))
    apply(settings, patch)
    difference(settings, after)
    assert (settings, patch, after) == copies
