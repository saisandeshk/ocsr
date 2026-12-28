import pytest

from _load import load_solution

coerce = load_solution(__file__).coerce


def one(value, kind):
    return coerce({"x": value}, {"x": kind})[0]["x"]


def refused(value, kind):
    with pytest.raises(ValueError) as e:
        coerce({"x": value}, {"x": kind})
    return str(e.value)


def test_right_types_stay_without_a_note():
    args = {"a": 1, "b": 2.5, "c": False, "d": "x", "e": [1], "f": 3}
    schema = {
        "a": "integer",
        "b": "number",
        "c": "boolean",
        "d": "string",
        "e": "list",
        "f": "number",
    }
    assert coerce(args, schema) == (args, [])


def test_whole_numbers_from_texts_and_floats():
    for value in ("5", " 5 ", "+5", "5.0", 5.0):
        got = one(value, "integer")
        assert got == 5 and type(got) is int
    assert one("-12", "integer") == -12


def test_numbers_keep_their_kind():
    assert (
        one("2.50", "number") == 2.5
        and type(one("5", "number")) is int
        and type(one("5.0", "number")) is float
    )


def test_what_can_be_read_in_two_ways_is_refused():
    for value in ("5 items", "1,000", "1e5", ".5", "5.", "", "nan", "five", None, [5]):
        assert refused(value, "integer") == f"x: {value} is no integer"
    assert (
        refused(5.5, "integer") == "x: 5.5 is no integer"
        and refused("0x10", "number") == "x: 0x10 is no number"
    )


def test_true_is_no_number_and_one_is_not_true():
    assert (
        refused(True, "integer") == "x: True is no integer"
        and refused(1, "boolean") == "x: 1 is no boolean"
    )
    assert (
        refused(True, "number") == "x: True is no number"
        and refused(False, "string") == "x: False is no string"
    )


def test_booleans_from_two_words_only():
    assert one("TRUE", "boolean") is True and one("false", "boolean") is False
    assert refused("yes", "boolean") == "x: yes is no boolean"


def test_texts_and_lists():
    assert one(5, "string") == "5" and refused(5.5, "string") == "x: 5.5 is no string"
    assert (
        one("a", "list") == ["a"]
        and one({"k": 1}, "list") == [{"k": 1}]
        and one([], "list") == []
    )


def test_the_notes_say_what_was_changed():
    args = {"n": "5", "other": 1, "flag": "True", "tags": "a", "free": "7"}
    fixed, notes = coerce(
        args, {"n": "integer", "flag": "boolean", "tags": "list", "other": "number"}
    )
    assert fixed == {"n": 5, "other": 1, "flag": True, "tags": ["a"], "free": "7"}
    assert notes == [
        "n: '5' became 5",
        "flag: 'True' became True",
        "tags: 'a' became ['a']",
    ]
    assert args == {"n": "5", "other": 1, "flag": "True", "tags": "a", "free": "7"}
