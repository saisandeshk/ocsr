import copy

import pytest

from _load import load_solution

mod = load_solution(__file__)
problems, execute = mod.problems, mod.execute

TOOLS = {
    "get": ({"key"}, {"version"}),
    "add": ({"a", "b"}, set()),
    "now": (set(), set()),
}


def step(name, tool, **args):
    return {"id": name, "tool": tool, "args": args}


def test_a_good_plan_has_no_problems():
    plan = [
        step("x", "get", key="k", version=2),
        step("t", "now"),
        step("y", "add", a="$x", b="$t"),
    ]
    assert problems(plan, TOOLS) == [] and problems([], TOOLS) == []


def test_missing_and_unknown_arguments_are_sorted():
    assert problems([step("s", "add", z=1, c=2)], TOOLS) == [
        "s: a is missing",
        "s: b is missing",
        "s: add takes no c",
        "s: add takes no z",
    ]
    many = {"all": (set("abcdefgh"), set())}
    want = [f"s: {name} is missing" for name in "abcdefgh"]
    assert problems([step("s", "all")], many) == want


def test_an_unknown_tool_says_nothing_about_arguments():
    assert problems([step("s", "fly", a=1, b="$later")], TOOLS) == [
        "s: there is no tool fly",
        "s: $later is not known yet",
    ]


def test_results_have_to_come_before_they_are_used():
    plan = [
        step("x", "get", key="$y"),
        step("y", "get", key="$y"),
        step("z", "get", key="$x"),
    ]
    assert problems(plan, TOOLS) == ["x: $y is not known yet", "y: $y is not known yet"]


def test_an_id_that_is_used_twice():
    plan = [step("x", "now"), step("x", "get"), step("y", "get", key="$x")]
    assert problems(plan, TOOLS) == ["x: the id is used twice", "x: key is missing"]


def test_all_problems_are_found_in_their_order():
    plan = [
        step("a", "get", key="$b", colour=1),
        step("b", "fly"),
        step("b", "add", a=1),
    ]
    assert problems(plan, TOOLS) == [
        "a: get takes no colour",
        "a: $b is not known yet",
        "b: there is no tool fly",
        "b: the id is used twice",
        "b: b is missing",
    ]


def test_references_become_results():
    calls = []

    def run(tool, args):
        calls.append((tool, args))
        return {"get": 20, "now": 3}.get(tool) or args["a"] + args["b"]

    plan = [
        step("x", "get", key="price $"),
        step("t", "now"),
        step("y", "add", a="$x", b="$t"),
        step("z", "add", a="$y", b=1),
    ]
    before = copy.deepcopy(plan)
    assert execute(plan, TOOLS, run) == {"x": 20, "t": 3, "y": 23, "z": 24}
    assert (
        calls[0] == ("get", {"key": "price $"})
        and calls[3] == ("add", {"a": 23, "b": 1})
        and plan == before
    )


def test_nothing_runs_if_the_last_step_is_wrong():
    calls = []
    with pytest.raises(ValueError) as e:
        execute(
            [step("x", "now"), step("y", "fly"), step("z", "get")],
            TOOLS,
            lambda *a: calls.append(a),
        )
    assert str(e.value) == "y: there is no tool fly\nz: key is missing" and calls == []
