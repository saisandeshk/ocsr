import copy

import pytest
from _load import load_solution

run = load_solution(__file__).run


def test_a_second_name_sees_the_change():
    assert run([("new", "a", [1]), ("bind", "b", "a"), ("append", "b", 2)]) == (
        {"a": [1, 2], "b": [1, 2]},
        [["a", "b"]],
    )


def test_a_copy_does_not():
    assert run([("new", "a", [1]), ("copy", "b", "a"), ("append", "a", 2)]) == (
        {"a": [1, 2], "b": [1]},
        [],
    )


def test_a_name_moves_on_and_the_others_stay():
    steps = [
        ("new", "a", [1]),
        ("bind", "b", "a"),
        ("new", "a", [9]),
        ("append", "a", 8),
    ]
    assert run(steps) == ({"a": [9, 8], "b": [1]}, [])


def test_equal_lists_are_not_shared():
    assert run([("new", "a", [1, 2]), ("new", "b", [1, 2])])[1] == []


def test_groups_are_sorted():
    steps = [
        ("new", "z", []),
        ("new", "y", []),
        ("bind", "a", "y"),
        ("bind", "m", "z"),
        ("bind", "b", "z"),
    ]
    assert run(steps)[1] == [["a", "y"], ["b", "m", "z"]]


def test_the_names_come_in_the_order_in_which_they_appeared():
    steps = [("new", "z", [1]), ("new", "a", [2]), ("new", "z", [3])]
    assert list(run(steps)[0].items()) == [("z", [3]), ("a", [2])]


def test_a_name_can_be_tied_to_itself():
    assert run([("new", "a", [1]), ("bind", "a", "a"), ("copy", "a", "a")]) == (
        {"a": [1]},
        [],
    )


def test_the_steps_belong_to_the_caller():
    steps = [("new", "a", [1]), ("append", "a", 2)]
    before = copy.deepcopy(steps)
    assert run(steps) == run(steps) == ({"a": [1, 2]}, [])
    assert steps == before


def test_the_same_list_in_two_steps_makes_two_lists():
    numbers = [1]
    state, shared = run(
        [("new", "a", numbers), ("new", "b", numbers), ("append", "a", 5)]
    )
    assert state == {"a": [1, 5], "b": [1]} and shared == []


def test_a_name_that_does_not_exist_yet():
    for step in (("bind", "b", "a"), ("copy", "b", "a"), ("append", "a", 1)):
        with pytest.raises(NameError):
            run([step])


def test_a_step_that_nobody_knows():
    with pytest.raises(ValueError):
        run([("delete", "a", None)])


def test_no_steps_leave_nothing():
    assert run([]) == ({}, [])


def test_it_agrees_with_python_itself():
    import random

    words = {
        "new": "{0} = {1}",
        "bind": "{0} = {1}",
        "copy": "{0} = list({1})",
        "append": "{0}.append({1})",
    }
    rng = random.Random(0)
    for _ in range(200):
        steps = [("new", name, [i]) for i, name in enumerate("abc")]
        for _ in range(12):
            kind = rng.choice(["new", "bind", "copy", "append", "append"])
            last = {"new": [rng.randrange(9)], "append": rng.randrange(9)}.get(
                kind, rng.choice("abc")
            )
            steps.append(
                (
                    kind,
                    rng.choice("abcd") if kind != "append" else rng.choice("abc"),
                    last,
                )
            )
        real = {}
        exec("\n".join(words[k].format(n, x) for k, n, x in steps), {}, real)
        state, shared = run(steps)
        assert state == real, steps
        assert all(
            (real[a] is real[b]) == any(a in g and b in g for g in shared)
            for a in real
            for b in real
            if a != b
        )
