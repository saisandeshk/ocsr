import time
from itertools import combinations

import numpy as np

from _load import load_solution

_module = load_solution(__file__)
candidates, frequent_sets = _module.candidates, _module.frequent_sets


def test_pairs_from_single_items():
    assert candidates([(1,), (2,), (5,)]) == [(1, 2), (1, 5), (2, 5)]


def test_a_missing_part_rules_a_set_out():
    # (2, 3) is missing, so (1, 2, 3) has no chance,
    # although (1, 2) and (1, 3) are there.
    assert candidates([(1, 2), (1, 3)]) == []
    assert candidates([(1, 2), (1, 3), (2, 3)]) == [(1, 2, 3)]


def test_every_part_of_a_larger_set():
    # Of (1, 2, 3, 4) all four parts are there,
    # of (1, 2, 3, 5) only (1, 2, 3) and (1, 2, 5).
    frequent = [(1, 2, 3), (1, 2, 4), (1, 3, 4), (2, 3, 4), (1, 2, 5)]
    assert candidates(frequent) == [(1, 2, 3, 4)]


def test_the_order_does_not_matter():
    pairs = [(2, 4), (1, 4), (2, 3), (1, 2), (3, 4), (1, 3)]
    assert (
        candidates(pairs)
        == candidates(pairs[::-1])
        == [(1, 2, 3), (1, 2, 4), (1, 3, 4), (2, 3, 4)]
    )


def test_nothing_to_build_from():
    assert candidates([]) == [] and candidates([(3,)]) == []


def test_random_pairs_against_all_combinations():
    rng = np.random.default_rng(0)
    pairs = [pair for pair in combinations(range(12), 2) if rng.random() < 0.6]
    want = [
        c
        for c in combinations(range(12), 3)
        if all(part in pairs for part in combinations(c, 2))
    ]
    assert 10 < len(want) < 200 and candidates(pairs) == want


def test_a_small_shop_by_hand():
    baskets = [["a", "b"], ["a", "b", "c"], ["a", "c"], ["d"]]
    want = {("a",): 3, ("b",): 2, ("c",): 2, ("a", "b"): 2, ("a", "c"): 2}
    assert frequent_sets(baskets, 2) == want


def test_random_baskets_against_counting_everything():
    rng = np.random.default_rng(1)
    baskets = [np.flatnonzero(rng.random(8) < 0.55).tolist() for _ in range(40)]
    want = {}
    for k in range(1, 9):
        for items in combinations(range(8), k):
            count = sum(set(items) <= set(basket) for basket in baskets)
            if count >= 5:
                want[items] = count
    assert max(map(len, want)) >= 4 and frequent_sets(baskets, 5) == want


def test_an_item_twice_and_items_out_of_order():
    baskets = [["tea", "tea", "jam"], ["jam", "tea"], ["tea"]]
    assert frequent_sets(baskets, 2) == {("jam",): 2, ("tea",): 3, ("jam", "tea"): 2}


def test_no_frequent_set_at_all():
    assert frequent_sets([[1], [2], [3]], 2) == {} and frequent_sets([[], []], 1) == {}


def test_many_items_and_few_sets_with_a_chance():
    # 1,000 pairs of neighbors in a row of 2,000 items: no three of them hang together.
    pairs = [(2 * i, 2 * i + 1) for i in range(1000)] + [(0, i) for i in range(2, 1000)]
    start = time.thread_time()
    got = candidates(pairs)
    # (0, 2i, 2i + 1) has all of its parts, for i from 1 to 499.
    assert got == [(0, 2 * i, 2 * i + 1) for i in range(1, 500)]
    assert time.thread_time() - start < 5


def test_rare_items_are_left_behind_at_once():
    # 70 items are in one basket only.
    # Whoever goes on with them has a million sets to count.
    baskets = [[0, 1, 2, 3]] * 5 + [list(range(4, 74))]
    start = time.thread_time()
    got = frequent_sets(baskets, 2)
    assert len(got) == 15 and set(got.values()) == {5}
    assert time.thread_time() - start < 1


def test_the_baskets_stay_as_they_were():
    baskets = [[2, 1, 1], [1, 2]]
    frequent_sets(baskets, 1)
    assert baskets == [[2, 1, 1], [1, 2]]
