import random
import time
from itertools import product

from _load import load_solution

mod = load_solution(__file__)
assign = mod.assign


def kept(before, after):
    return sum(len(set(own) & set(before.get(name, ()))) for name, own in after.items())


def check(partitions, members, before):
    after = assign(partitions, members, before)
    assert list(sorted(after)) == sorted(members)
    assert sorted(p for own in after.values() for p in own) == list(range(partitions))
    assert all(list(own) == sorted(own) for own in after.values())
    sizes = [len(own) for own in after.values()]
    assert max(sizes) - min(sizes) <= 1
    return kept(before, after)


def test_the_first_distribution_is_even():
    assert check(10, ["x", "y", "z"], {}) == 0
    assert assign(3, ["only"], {}) == {"only": [0, 1, 2]}


def test_nothing_changes_without_a_reason():
    before = {"a": [0, 5, 6], "b": [1, 2], "c": [3, 4]}
    assert assign(7, ["c", "a", "b"], before) == before


def test_somebody_joins_the_group():
    before = {"a": [0, 1, 2, 3, 4], "b": [5, 6, 7, 8, 9]}
    assert check(10, ["a", "b", "c"], before) == 7


def test_somebody_leaves_the_group():
    before = {"a": [0, 1], "b": [2, 3], "c": [4, 5]}
    assert check(6, ["a", "c"], before) == 4


def test_whoever_had_more_keeps_one_more():
    # Seven for three: one gets 3, and only b can keep three.
    before = {"a": [0], "b": [1, 2, 3, 4], "c": [5]}
    assert check(7, ["a", "b", "c"], before) == 5
    assert len(assign(7, ["a", "b", "c"], before)["b"]) == 3


def test_more_members_than_partitions():
    assert check(2, ["a", "b", "c", "d"], {"d": [0, 1]}) == 1
    assert assign(1, ["a", "b", "c"], {"c": [0]}) == {"a": [], "b": [], "c": [0]}


def test_new_partitions_and_a_different_group():
    assert check(8, ["a", "b"], {"a": [0, 1], "b": [2, 3]}) == 4
    assert check(4, ["x", "y"], {"a": [0, 1], "b": [2, 3]}) == 0


def test_the_former_distribution_is_not_changed():
    before = {"a": [3, 1, 0], "b": [2]}
    assign(6, ["a", "b", "c"], before)
    assert before == {"a": [3, 1, 0], "b": [2]}


def test_all_distributions_of_small_cases():
    rng = random.Random(4)
    for _ in range(120):
        n, names = rng.randint(1, 5), "abc"[: rng.randint(1, 3)]
        before = {name: [] for name in "abcz"}
        for p in range(n):
            if rng.random() < 0.85:
                before[rng.choice("aabcz")].append(p)
        best = 0
        for owners in product(names, repeat=n):
            sizes = [owners.count(name) for name in names]
            if max(sizes) - min(sizes) <= 1:
                best = max(best, sum(p in before[o] for p, o in enumerate(owners)))
        assert check(n, list(names), before) == best


def test_many_partitions_are_distributed_quickly():
    names = [f"m{i}" for i in range(300)]
    began = time.thread_time()
    before = assign(60_000, names, {})
    assert check(60_000, names[10:], before) == 58_000
    assert time.thread_time() - began < 1
