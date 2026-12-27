import numpy as np

from _load import load_solution

names_of = load_solution(__file__).names_of


def test_two_names_for_one_list():
    a = [1, 2]
    b = a
    assert names_of(a, {"b": b, "a": a, "x": "other"}) == ["a", "b"]


def test_an_equal_list_is_another_object():
    a, c = [1, 2], [1, 2]
    assert names_of(a, {"a": a, "c": c}) == ["a"]
    assert names_of([1, 2], {"a": a, "c": c}) == []


def test_equal_numbers_of_different_kinds():
    space = {"yes": True, "one": 1, "real": 1.0}
    assert names_of(True, space) == ["yes"] and names_of(1, space) == ["one"]


def test_the_names_come_in_alphabetical_order():
    def f(): ...

    assert names_of(f, {"z": f, "m": f, "a": print, "b": f}) == ["b", "m", "z"]


def test_after_an_assignment_the_label_is_somewhere_else():
    a = [1]
    b = a
    a = "hello"
    assert names_of(b, {"a": a, "b": b}) == ["b"]


def test_a_change_does_not_make_it_another_object():
    a = [1]
    b = a
    a.append(2)
    assert names_of(a, {"a": a, "b": b}) == ["a", "b"]


def test_arrays_are_asked_who_they_are_and_not_what_they_hold():
    x = np.zeros(3)
    assert names_of(x, {"x": x, "y": np.zeros(3), "part": x[:]}) == ["x"]


def test_nothing_and_an_empty_dict():
    assert names_of(None, {"a": None, "b": 0, "c": ""}) == ["a"]
    assert names_of(None, {}) == []


def test_the_dict_is_left_as_it_was():
    space = {"b": 1, "a": 2}
    names_of(2, space)
    assert list(space.items()) == [("b", 1), ("a", 2)]
