import pytest

from _load import load_solution

Library = load_solution(__file__).Library


def one(lib):
    return 1


def add_one(lib, x):
    return x + lib.run("one")


def test_a_skill_that_works_is_taken_in():
    lib = Library()
    assert lib.add("one", one, lambda lib: lib.run("one") == 1) == []
    assert lib.run("one") == 1 and lib.names() == ["one"]


def test_a_skill_that_fails_is_not_there_afterwards():
    lib = Library()
    assert lib.add("one", one, lambda lib: lib.run("one") == 2) == ["one"]
    assert lib.names() == []
    with pytest.raises(KeyError):
        lib.run("one")


def test_skills_call_each_other():
    lib = Library()
    lib.add("one", one, lambda lib: True)
    assert lib.add("add_one", add_one, lambda lib: lib.run("add_one", 5) == 6) == []
    assert lib.run("add_one", 41) == 42


def test_an_error_in_a_check_counts_as_a_failure():
    lib = Library()
    assert lib.add("add_one", add_one, lambda lib: lib.run("add_one", 5) == 6) == [
        "add_one"
    ]
    assert lib.names() == []


def test_a_new_version_must_not_break_others():
    lib = Library()
    lib.add("one", one, lambda lib: lib.run("one") == 1)
    lib.add("add_one", add_one, lambda lib: lib.run("add_one", 1) == 2)
    # It passes its own check, and the other one fails.
    assert lib.add("one", lambda lib: "1", lambda lib: lib.run("one") == "1") == [
        "add_one"
    ]
    assert lib.run("one") == 1 and lib.run("add_one", 1) == 2


def test_a_better_version_takes_the_place_of_the_old_one():
    lib = Library()
    lib.add("one", one, lambda lib: lib.run("one") == 1)
    lib.add(
        "two",
        lambda lib: 2 * lib.run("one"),
        lambda lib: lib.run("two") == 2 * lib.run("one"),
    )
    # The old check would fail with the new version.
    # It has gone together with the old one.
    assert lib.add("one", lambda lib: 1.5, lambda lib: lib.run("one") == 1.5) == []
    assert lib.run("two") == 3 and lib.names() == ["one", "two"]


def test_all_failed_checks_are_named_in_order():
    lib = Library()
    lib.add("one", one, lambda lib: True)
    lib.add("b", add_one, lambda lib: lib.run("b", 1) == 2)
    lib.add("a", add_one, lambda lib: lib.run("a", 1) == 2)
    assert lib.add("one", lambda lib: 7, lambda lib: False) == ["one", "b", "a"]
    assert lib.add("c", one, lambda lib: 0) == ["c"] and lib.names() == [
        "one",
        "b",
        "a",
    ]


def test_after_a_failure_the_old_check_is_back():
    lib = Library()
    lib.add("one", one, lambda lib: lib.run("one") == 1)
    lib.add("one", lambda lib: 5, lambda lib: False)
    asked = []
    assert (
        lib.add("two", lambda lib: 2, lambda lib: asked.append(lib.run("one")) or True)
        == []
    )
    assert asked == [1]


def test_errors_and_arguments_go_through_run():
    lib = Library()
    lib.add("half", lambda lib, a, b: a / b, lambda lib: lib.run("half", 4, 2) == 2)
    with pytest.raises(ZeroDivisionError):
        lib.run("half", 1, 0)


def test_two_libraries_are_apart():
    a, b = Library(), Library()
    a.add("one", one, lambda lib: True)
    assert b.names() == []
