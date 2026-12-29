import random
import time
from itertools import combinations

import pytest

from _load import load_solution

mod = load_solution(__file__)
cut_sets, chance, share = mod.cut_sets, mod.chance, mod.share
AnyOf, AllOf = mod.AnyOf, mod.AllOf


def sets(*texts):
    return {frozenset(text) for text in texts}


def fails(tree, broken):
    if isinstance(tree, str):
        return tree in broken
    results = [fails(branch, broken) for branch in tree.branches]
    return any(results) if isinstance(tree, AnyOf) else all(results)


def test_a_leaf_and_the_two_kinds_of_nodes():
    assert cut_sets("a") == sets("a")
    assert cut_sets(AnyOf(["a", "b"])) == sets("a", "b")
    assert cut_sets(AllOf(["a", "b"])) == sets("ab")
    assert cut_sets(AllOf([AnyOf(["a", "b"]), AnyOf(["c", "d"])])) == sets(
        "ac", "ad", "bc", "bd"
    )


def test_a_part_that_both_branches_need():
    tree = AllOf([AnyOf(["a", "x"]), AnyOf(["b", "x"])])
    assert cut_sets(tree) == sets("x", "ab")
    assert cut_sets(AllOf(["a", "a"])) == sets("a")


def test_a_larger_set_gives_way_to_a_smaller_one():
    assert cut_sets(AnyOf([AllOf(["a", "b", "c"]), AllOf(["b", "c"])])) == sets("bc")
    assert cut_sets(AnyOf([AllOf(["a", "b"]), "a"])) == sets("a")


def test_two_of_three_copies():
    pairs = [AllOf([a, b]) for a, b in combinations("abc", 2)]
    assert cut_sets(AnyOf(pairs)) == sets("ab", "ac", "bc")


def random_tree(rng, depth):
    if depth == 0 or rng.random() < 0.2:
        return rng.choice("abcdefg")
    kind = rng.choice([AnyOf, AllOf])
    return kind([random_tree(rng, depth - 1) for _ in range(rng.randint(1, 3))])


def test_random_trees_against_all_combinations():
    rng = random.Random(1)
    for _ in range(150):
        tree = random_tree(rng, 3)
        found = []
        for size in range(8):
            for chosen in map(frozenset, combinations("abcdefg", size)):
                if fails(tree, chosen) and not any(small <= chosen for small in found):
                    found.append(chosen)
        assert cut_sets(tree) == set(found)


def test_the_probability_is_nearly_right_and_never_too_small():
    rng = random.Random(2)
    for _ in range(20):
        tree = random_tree(rng, 3)
        p = {part: rng.uniform(0.001, 0.02) for part in "abcdefg"}
        exact = 0.0
        for size in range(8):
            for broken in combinations("abcdefg", size):
                if fails(tree, broken):
                    q = 1.0
                    for part, value in p.items():
                        q *= value if part in broken else 1 - value
                    exact += q
        found = chance(cut_sets(tree), p)
        assert exact - 1e-12 <= found <= exact * 1.1


def test_what_would_vanish_with_each_part():
    p = {"a": 0.1, "b": 0.2, "c": 0.02}
    found = share(sets("ab", "c"), p)
    assert found == {
        "a": pytest.approx(0.5),
        "b": pytest.approx(0.5),
        "c": pytest.approx(0.5),
    }
    assert share(sets("ab", "bc"), p)["b"] == pytest.approx(1)


def test_dozens_of_parts_are_no_problem():
    began = time.thread_time()
    chains = [AnyOf([f"{side}{i}" for i in range(15)] + ["net"]) for side in "ab"]
    pairs = [AllOf([f"x{i}", f"y{i}", "z"]) for i in range(15)]
    found = cut_sets(AnyOf([AllOf(chains), *pairs]))
    assert len(found) == 15 * 15 + 1 + 15 and frozenset(["net"]) in found
    assert time.thread_time() - began < 1
