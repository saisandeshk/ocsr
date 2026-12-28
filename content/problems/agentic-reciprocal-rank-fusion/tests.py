import inspect

from _load import load_solution

_module = load_solution(__file__)
reciprocal_rank_fusion, fuse_searches = (
    _module.reciprocal_rank_fusion,
    _module.fuse_searches,
)


def test_one_list_stays_as_it_is():
    assert reciprocal_rank_fusion([["c", "a", "b"]]) == ["c", "a", "b"]


def test_two_second_places_beat_one_first():
    # k = 1: a has 1/2, b has 1/3 + 1/3, c has 1/2.
    assert reciprocal_rank_fusion([["a", "b"], ["c", "b"]], k=1) == ["b", "a", "c"]


def test_a_small_k_favors_the_top():
    # k = 0: a and c have 1, b and d have 1/2 + 1/3 or 1/3 + 1/2.
    lists = [["a", "b", "d"], ["c", "d", "b"]]
    assert reciprocal_rank_fusion(lists, k=0) == ["a", "c", "b", "d"]
    assert reciprocal_rank_fusion(lists, k=60) == ["b", "d", "a", "c"]


def test_ranks_count_from_one():
    # k = 1: a has 1/2, b has 1/3 + 1/4.
    # Counted from 0, a would be ahead with 1 against 1/2 + 1/3.
    lists = [["a", "b", "d"], ["c", "d", "b"]]
    assert reciprocal_rank_fusion(lists, k=1) == ["b", "d", "a", "c"]


def test_equal_points_are_ordered_by_name():
    assert reciprocal_rank_fusion([["b"], ["a"], ["c"]]) == ["a", "b", "c"]


def test_sixty_is_the_default():
    for function in (reciprocal_rank_fusion, fuse_searches):
        assert inspect.signature(function).parameters["k"].default == 60


def test_empty_lists_and_empty_searches():
    assert reciprocal_rank_fusion([]) == [] and reciprocal_rank_fusion(
        [[], ["a"], []]
    ) == ["a"]
    assert fuse_searches([]) == [] and fuse_searches([{}, {"a": 1.0}]) == ["a"]


def test_raw_scores_are_ranked_from_high_to_low():
    assert fuse_searches([{"a": 0.1, "b": 0.9, "c": 0.5}]) == ["b", "c", "a"]


def test_the_scale_of_a_search_does_not_matter():
    words, meaning = {"a": 30.0, "b": 20.0, "c": 10.0}, {"c": 0.9, "b": 0.8, "d": 0.1}
    want = fuse_searches([words, meaning])
    assert fuse_searches([{d: s / 1000 for d, s in words.items()}, meaning]) == want
    assert fuse_searches([words, {d: 50 * s - 100 for d, s in meaning.items()}]) == want


def test_equal_scores_are_ordered_by_name():
    # b was found first and is second, so all three have 1 point: 1, 1/2 + 1/2 and 1.
    assert fuse_searches([{"b": 1.0, "a": 1.0}, {"b": 2.0, "c": 3.0}], k=0) == [
        "a",
        "b",
        "c",
    ]
    assert fuse_searches([{"b": 1.0, "a": 1.0}]) == ["a", "b"]


def test_the_value_of_k_is_handed_on():
    searches = [{"a": 9.0, "b": 8.0, "d": 7.0}, {"c": 0.9, "d": 0.8, "b": 0.7}]
    assert fuse_searches(searches, k=0) == ["a", "c", "b", "d"]
    assert fuse_searches(searches, k=60) == ["b", "d", "a", "c"]


def test_the_arguments_stay_as_they_were():
    lists, searches = [["b", "a"], ["a"]], [{"b": 1.0, "a": 2.0}]
    reciprocal_rank_fusion(lists)
    fuse_searches(searches)
    assert lists == [["b", "a"], ["a"]] and list(searches[0].items()) == [
        ("b", 1.0),
        ("a", 2.0),
    ]
