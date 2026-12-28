import copy
import time

from _load import load_solution

mod = load_solution(__file__)
freeze, first_runs = mod.freeze, mod.first_runs


def same(a, b):
    """Equal as keys, and really usable as such."""
    return freeze(b) in {freeze(a): 1}


def test_plain_values_and_flat_lists():
    assert same(3, 3) and same("a", "a") and same(None, None) and not same("1", 1)
    assert (
        same([1, 2], [1, 2])
        and not same([1, 2], [2, 1])
        and not same([1, 2], [1, 2, 2])
    )


def test_a_tuple_is_the_same_as_a_list():
    assert same((1, 2), [1, 2]) and same([(1, [2])], ([1, (2,)],))


def test_the_order_of_a_dictionary_does_not_count():
    assert same({"a": 1, "b": 2}, {"b": 2, "a": 1}) and not same(
        {"a": 1, "b": 2}, {"a": 2, "b": 1}
    )


def test_differences_deep_inside_are_seen():
    one = {"net": {"layers": [{"size": 8, "drop": None}, {"size": 4}]}}
    two = copy.deepcopy(one)
    assert same(one, two)
    two["net"]["layers"][1]["size"] = 5
    assert not same(one, two)


def test_empty_things_of_different_kinds_differ():
    kinds = [[], {}, set(), None, "", 0]
    assert first_runs(kinds) == [0, 1, 2, 3, 4, 5]


def test_a_dictionary_is_not_the_list_of_its_pairs():
    assert (
        not same({"a": 1}, [["a", 1]])
        and not same({"a": 1}, {("a", 1)})
        and not same([1, 2], {1, 2})
    )


def test_keys_that_cannot_be_sorted_together():
    assert same({1: "x", "1": "y", None: 0}, {None: 0, "1": "y", 1: "x"}) and not same(
        {1: "x"}, {"1": "x"}
    )


def test_sets_have_no_order():
    assert same({"tags": {"a", "b", "c"}}, {"tags": {"c", "a", "b"}}) and same(
        {(1, 2)}, {(1, 2)}
    )


def test_the_first_of_equal_settings():
    a, b = {"x": [1]}, {"x": [2]}
    assert (
        first_runs([a, b, {"x": (1,)}, b, a]) == [0, 1, 0, 1, 0]
        and first_runs([]) == []
    )


def test_many_settings_are_not_compared_with_each_other():
    configs = [{"seed": i % 10_000, "layers": [64, i % 7]} for i in range(20_000)]
    began = time.process_time()
    got = first_runs(configs)
    assert (
        time.process_time() - began < 3
        and got[:3] == [0, 1, 2]
        and len(set(got)) == 20_000
    )


def test_what_came_in_is_not_changed():
    config = {"a": [1, {"b": {2}}]}
    before = copy.deepcopy(config)
    freeze(config)
    assert config == before and type(config["a"]) is list
