import itertools

from _load import load_solution

_module = load_solution(__file__)
my_map = _module.my_map
my_filter = _module.my_filter


def test_every_item_goes_through_the_function():
    assert list(my_map(len, ["one", "three", ""])) == [3, 5, 0]


def test_several_sources_side_by_side():
    assert list(my_map(lambda a, b, c: a + b * c, [1, 2], [10, 20], [3, 4])) == [31, 82]


def test_it_ends_with_the_shortest_source():
    assert list(my_map(pow, [2, 3, 4], [5, 2])) == [32, 9]
    assert list(my_map(max, [1, 2], itertools.count(5))) == [5, 6]


def test_only_what_fits_gets_through():
    assert list(my_filter(str.isdigit, ["7", "x", "12"])) == ["7", "12"]


def test_the_items_come_out_and_not_the_answers():
    assert list(my_filter(lambda x: x - 1, [0, 1, 2])) == [0, 2]


def test_without_a_predicate_the_items_speak_for_themselves():
    assert list(my_filter(None, ["a", "", 0, None, 5, [], [0]])) == ["a", 5, [0]]


def test_nothing_is_computed_before_it_is_asked_for():
    seen = []
    doubled = my_map(lambda x: seen.append(x) or 2 * x, itertools.count(1))
    assert seen == []
    assert next(doubled) == 2 and next(doubled) == 4 and seen == [1, 2]
    even = my_filter(lambda x: seen.append(x) or x % 2 == 0, itertools.count(1))
    seen.clear()
    assert next(even) == 2 and seen == [1, 2]


def test_a_chain_takes_one_item_through_all_steps():
    order = []
    kept = my_filter(lambda x: order.append(f"p{x}") or x > 1, [1, 2, 3])
    assert list(my_map(lambda x: order.append(f"f{x}") or x, kept)) == [2, 3]
    assert order == ["p1", "p2", "f2", "p3", "f3"]


def test_nothing_goes_in_and_nothing_comes_out():
    assert list(my_map(len, [])) == [] and list(my_filter(None, [])) == []
