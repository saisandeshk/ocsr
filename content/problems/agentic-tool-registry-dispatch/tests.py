import pytest

from _load import load_solution

Toolbox = load_solution(__file__).Toolbox


def filled():
    box, ran = Toolbox(), []

    @box.add
    def divide(a: float, b: float = 2) -> float:
        """
        A quotient.
        And more about it.
        """
        ran.append((a, b))
        return a / b

    @box.add
    def ask(question):
        """Asks nobody."""
        ran.append(question)

    @box.add
    def broken(n: int):
        """Has a mistake inside."""
        ran.append(n)
        return len(n)

    return box, ran


def test_a_call_gives_the_result():
    box, ran = filled()
    assert box.call("divide", {"b": 4, "a": 10}) == {"ok": True, "result": 2.5}
    assert box.call("divide", {"a": 10}) == {"ok": True, "result": 5} and ran == [
        (10, 4),
        (10, 2),
    ]


def test_a_result_of_none_is_a_result():
    assert filled()[0].call("ask", {"question": "why?"}) == {"ok": True, "result": None}


def test_an_unknown_tool_shows_the_others():
    assert filled()[0].call("multiply", {}) == {
        "ok": False,
        "error": "no tool 'multiply', only ask, broken, divide",
    }


def test_an_exception_becomes_an_answer():
    got = filled()[0].call("divide", {"a": 1, "b": 0})
    assert got == {"ok": False, "error": "ZeroDivisionError: division by zero"}


def test_wrong_arguments_are_found_before_the_tool_runs():
    box, ran = filled()
    for arguments in ({}, {"b": 1}, {"a": 1, "c": 2}):
        got = box.call("divide", arguments)
        assert not got["ok"] and got["error"].startswith("wrong arguments: ")
    assert "'c'" in box.call("divide", {"a": 1, "c": 2})["error"] and ran == []


def test_a_type_error_inside_the_tool_is_not_about_the_call():
    box, ran = filled()
    got = box.call("broken", {"n": 5})
    assert (
        got["error"].startswith("TypeError: ")
        and "len()" in got["error"]
        and ran == [5]
    )


def test_the_tools_describe_themselves():
    assert filled()[0].describe() == [
        "ask(question): Asks nobody.",
        "broken(n: int): Has a mistake inside.",
        "divide(a: float, b: float = 2): A quotient.",
    ]
    assert Toolbox().describe() == []


def test_blanks_behind_the_first_line_are_left_out():
    def rest():
        pass

    rest.__doc__ = "Does nothing.  \n\n    And that slowly."
    box = Toolbox()
    box.add(rest)
    assert box.describe() == ["rest(): Does nothing."]


def test_a_name_can_be_taken_only_once():
    box, _ = filled()

    def ask(other):
        """Another one."""

    with pytest.raises(ValueError):
        box.add(ask)
    assert box.describe()[0] == "ask(question): Asks nobody."


def test_adding_gives_the_function_back():
    box = Toolbox()

    def twice(x):
        """Two times x."""
        return 2 * x

    assert box.add(twice) is twice
