from collections import defaultdict

from _load import load_solution

_module = load_solution(__file__)
collect = _module.collect
risky_defaults = _module.risky_defaults


def test_each_call_starts_with_a_new_list():
    assert [collect(1), collect(2), collect(3)] == [[1], [2], [3]]


def test_a_list_that_was_given_is_used():
    mine = [0]
    assert collect(1, mine) is mine and mine == [0, 1]


def test_an_empty_list_that_was_given_is_used_too():
    mine = []
    assert collect(1, into=mine) is mine and mine == [1]


def test_what_was_returned_belongs_to_the_caller():
    first = collect(1)
    first.append(99)
    assert collect(2) == [2]


def test_lists_dicts_and_sets_are_risky():
    def f(a, b=[], c={}, d=set(), e=bytearray()): ...

    assert risky_defaults(f) == ["b", "c", "d", "e"]


def test_what_cannot_change_is_not_risky():
    def f(a, b=None, c=0, d="x", e=(1, 2), g=frozenset(), h=print): ...

    assert risky_defaults(f) == []


def test_parameters_that_go_by_name_are_seen_too():
    def f(a, *rest, b=[], c=1, **more): ...

    def g(*, z={}, a=[]): ...

    assert risky_defaults(f) == ["b"] and risky_defaults(g) == ["z", "a"]


def test_relatives_of_a_dict_are_risky():
    def f(a=defaultdict(list)): ...

    assert risky_defaults(f) == ["a"]


def test_the_function_is_not_called():
    def f(a=[]):
        raise AssertionError("it was called")

    assert risky_defaults(f) == ["a"]


def test_the_repaired_function_passes_its_own_check():
    assert risky_defaults(collect) == []
