from _load import load_solution

check = load_solution(__file__).check_arguments
KINDS = ("string", "integer", "number", "boolean")


def one(kind, value, **rule):
    return check({"x": value}, {"x": {"type": kind, **rule}})


def test_a_good_call_has_no_problems():
    schema = {
        "q": {"type": "string", "required": True},
        "k": {"type": "integer", "min": 1, "max": 9},
    }
    assert (
        check({"q": "cats", "k": 1}, schema)
        == check({"q": "", "k": 9}, schema)
        == check({"q": "x"}, schema)
        == []
    )
    assert check({}, {}) == []


def test_only_required_arguments_may_be_missing():
    schema = {
        "a": {"type": "string", "required": True},
        "b": {"type": "string"},
        "c": {"type": "string", "required": False},
    }
    assert check({}, schema) == ["a: missing"]


def test_an_unknown_name_shows_the_right_ones():
    schema = {"to": {"type": "string"}, "body": {"type": "string"}}
    assert check({"text": "hi"}, schema) == ["text: unknown, expected one of body, to"]


def test_every_type_accepts_its_own_values():
    values = {"string": "x", "integer": 3, "number": 0.5, "boolean": False}
    for kind in KINDS:
        assert one(kind, values[kind]) == []
    assert one("number", 7) == []


def test_wrong_types_are_named():
    assert one("integer", "two") == ["x: expected integer, got string"]
    assert one("string", 5) == ["x: expected string, got integer"]
    assert one("integer", 2.0) == ["x: expected integer, got number"]
    for value, name in (([1], "array"), ({"a": 1}, "object"), (None, "null")):
        assert one("string", value) == [f"x: expected string, got {name}"]


def test_true_is_no_number():
    assert one("integer", True) == ["x: expected integer, got boolean"]
    assert one("number", False) == ["x: expected number, got boolean"] and one(
        "boolean", 1
    ) == ["x: expected boolean, got integer"]


def test_choices_and_limits():
    assert one("string", "K", choices=["F", "C"]) == ["x: must be one of 'F', 'C'"]
    assert one("integer", 0, min=1, max=5) == ["x: must be at least 1"]
    assert one("number", 5.1, min=1, max=5) == ["x: must be at most 5"]


def test_after_a_wrong_type_nothing_else_is_said():
    assert one("integer", "two", min=1, max=5, choices=[1, 2]) == [
        "x: expected integer, got string"
    ]


def test_a_wrong_type_does_not_hide_what_is_wrong_elsewhere():
    schema = {
        "a": {"type": "integer"},
        "b": {"type": "integer", "max": 3},
        "c": {"type": "string", "required": True},
    }
    assert check({"a": "two", "b": 9}, schema) == [
        "a: expected integer, got string",
        "b: must be at most 3",
        "c: missing",
    ]


def test_all_problems_come_at_once_and_sorted():
    schema = {
        "a": {"type": "string", "required": True},
        "z": {"type": "integer", "max": 3},
    }
    got = check({"z": 9, "m": 1, "b": 2}, schema)
    assert got == [
        "a: missing",
        "b: unknown, expected one of a, z",
        "m: unknown, expected one of a, z",
        "z: must be at most 3",
    ]
