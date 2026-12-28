import numpy as np

from _load import load_solution

mod = load_solution(__file__)
first_given, settings = mod.first_given, mod.settings


def test_the_first_value_wins():
    assert first_given(3, 5) == 3 and first_given(None, 5, 7) == 5


def test_what_counts_as_false_is_a_value_too():
    for value in (0, 0.0, "", False, (), {}):
        got = first_given(None, value, 5)
        assert got == value and type(got) is type(value)


def test_nothing_given_is_none():
    assert first_given() is None and first_given(None, None) is None


def test_an_array_or_a_list_comes_back_itself():
    array, empty = np.zeros(3), []
    assert (
        first_given(None, array, 1) is array and first_given(None, empty, [1]) is empty
    )


def test_a_zero_that_was_typed_stays():
    got = settings({"rate": 0, "log": False}, {"rate": 0.1, "log": True, "seed": 1})
    assert got == {"rate": 0, "log": False, "seed": 1}


def test_none_leaves_it_to_the_next_place():
    assert settings({"a": None, "b": 2}, {"a": None}, {"a": 7, "b": 8}) == {
        "a": 7,
        "b": 2,
    }


def test_a_key_of_any_place_is_there():
    assert settings({"a": 1}, {"b": ""}, {"c": [], "a": 3}) == {
        "a": 1,
        "b": "",
        "c": [],
    }


def test_a_key_that_nobody_fills_stays_with_none():
    assert settings({"a": None}, {"b": 1, "a": None}) == {"a": None, "b": 1}


def test_no_places_and_the_inputs_stay():
    assert settings() == {}
    typed, defaults = {"a": None}, {"a": 1, "b": 2}
    got = settings(typed, defaults)
    got["c"] = 3
    assert typed == {"a": None} and defaults == {"a": 1, "b": 2}
