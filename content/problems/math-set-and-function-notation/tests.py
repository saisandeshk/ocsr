import pytest

from _load import load_solution

_module = load_solution(__file__)
function_faults = _module.function_faults
undo = _module.undo


def test_a_table_without_faults():
    assert function_faults([("a", 1), ("b", 2)], {"a", "b"}) == (set(), set())


def test_one_input_is_missing_and_one_is_ambiguous():
    rows = [("the", 0), ("cat", 1), ("cat", 2), ("sat", 3)]
    assert function_faults(rows, {"the", "cat", "sat", "mat"}) == ({"mat"}, {"cat"})


def test_the_same_pair_twice_is_no_fault():
    assert function_faults([("a", 1), ("a", 1), ("a", 1)], {"a"}) == (set(), set())


def test_inputs_may_share_an_output():
    assert function_faults([(x, x * x) for x in range(-3, 4)], set(range(-3, 4))) == (
        set(),
        set(),
    )


def test_the_way_back_from_squares_fails_in_both_ways():
    back = [(x * x, x) for x in range(-2, 3)]
    assert function_faults(back, {0, 1, 2, 3, 4}) == ({2, 3}, {1, 4})
    assert function_faults(back, {0}) == (set(), set())


def test_without_any_pair_everything_is_missing():
    assert function_faults([], {1, 2}) == ({1, 2}, set())
    assert function_faults([], set()) == (set(), set())


def test_there_and_back_again():
    table = {f"word {i}": 7 * i for i in range(100)}
    back = undo(table)
    assert all(back[table[word]] == word for word in table) and len(back) == 100
    assert undo({}) == {}


def test_a_shared_output_cannot_be_undone():
    with pytest.raises(ValueError):
        undo({"a": 1, "b": 2, "c": 1})


def test_nothing_that_was_passed_in_is_changed():
    pairs, domain, table = [("a", 1), ("b", 2)], {"a", "c"}, {"a": 1, "b": 2}
    function_faults(pairs, domain)
    undo(table)
    assert (pairs, domain, table) == (
        [("a", 1), ("b", 2)],
        {"a", "c"},
        {"a": 1, "b": 2},
    )
