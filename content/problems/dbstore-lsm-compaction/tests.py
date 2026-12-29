import random
import time

from _load import load_solution

mod = load_solution(__file__)
merge, Tree = mod.merge, mod.Tree


def by_dictionary(new, old, last):
    both = dict(old) | dict(new)
    return sorted((k, v) for k, v in both.items() if v is not None or not last)


def test_two_runs_become_one():
    new, old = [(1, "a"), (4, "b")], [(2, "x"), (3, "y"), (9, "z")]
    want = [(1, "a"), (2, "x"), (3, "y"), (4, "b"), (9, "z")]
    assert merge(new, old, False) == want == merge(old, new, True)
    assert merge([], old, False) == old and merge(new, [], True) == new
    assert merge([], [], True) == []


def test_the_newer_entry_counts():
    assert merge([(2, "new")], [(1, "a"), (2, "old"), (3, "c")], False) == [
        (1, "a"),
        (2, "new"),
        (3, "c"),
    ]


def test_deletions_stay_until_the_last_level():
    new, old = [(2, None), (5, None)], [(1, "a"), (2, "b"), (3, None)]
    assert merge(new, old, False) == [(1, "a"), (2, None), (3, None), (5, None)]
    assert merge(new, old, True) == [(1, "a")]


def test_random_runs_agree_with_dictionaries():
    rng = random.Random(0)
    for _ in range(300):
        runs = [
            [(k, rng.choice([None, 0, 7])) for k in sorted(rng.sample(range(12), n))]
            for n in (rng.randint(0, 8), rng.randint(0, 8))
        ]
        before = [list(r) for r in runs]
        for last in (True, False):
            assert merge(*runs, last) == by_dictionary(*runs, last)
        assert runs == before


def test_a_merge_goes_through_the_runs_once():
    new = [(2 * i, i) for i in range(100_000)]
    old = [(2 * i + 1, i) for i in range(100_000)]
    start = time.thread_time()
    assert len(merge(new, old, False)) == 200_000
    assert time.thread_time() - start < 2


def test_changes_wait_in_memory_until_there_are_enough():
    tree = Tree(limit=3, grow=2)
    tree.put("a", 1)
    tree.put("a", 2)
    tree.put("b", 3)
    assert tree.levels == [] and tree.written == 0 and tree.get("a") == 2
    tree.put("c", 4)
    assert tree.levels == [[("a", 2), ("b", 3), ("c", 4)]] and tree.written == 3
    assert tree.get("a") == 2 and tree.get("nobody") is None


def test_a_level_that_is_too_large_sinks():
    tree = Tree(limit=1, grow=2)  # levels of 2, 4 and 8
    for key in range(3):
        tree.put(key, key)
    # 1 + 2 + 3 entries in level 0, and then 3 more in level 1.
    assert tree.levels == [[], [(0, 0), (1, 1), (2, 2)]] and tree.written == 9
    tree.put(3, 3)
    assert tree.levels == [[(3, 3)], [(0, 0), (1, 1), (2, 2)]]
    tree.put(4, 4)
    tree.put(5, 5)
    # Six are too many for level 1 as well.
    assert tree.levels == [[], [], [(i, i) for i in range(6)]]
    assert tree.written == 9 + (1 + 2 + 3) + 6 + 6


def test_a_deleted_key_does_not_come_back():
    tree = Tree(limit=1, grow=2)
    for key in range(3):
        tree.put(key, "old")
    tree.delete(1)
    assert tree.get(1) is None and tree.levels[0] == [(1, None)]
    tree.put(5, "x")
    assert tree.get(1) is None and tree.get(0) == "old"
    tree.put(6, "x")
    # The sign has met the old value in the lowest level, and both are gone.
    assert tree.get(1) is None and all(k != 1 for run in tree.levels for k, _ in run)


def test_a_level_can_become_empty():
    tree = Tree(limit=2, grow=2)
    tree.put("a", 1)
    tree.put("b", 1)
    tree.delete("a")
    tree.delete("b")
    assert tree.levels == [[]] and tree.written == 2 and tree.get("a") is None


def test_zero_is_a_value():
    tree = Tree(limit=1, grow=2)
    tree.put("a", 0)
    assert tree.get("a") == 0 and tree.levels == [[("a", 0)]]


def test_a_long_life_agrees_with_a_dictionary():
    for limit, grow in ((1, 2), (4, 3), (7, 10)):
        rng, tree, want = random.Random(limit), Tree(limit, grow), {}
        for step in range(3000):
            key = rng.randrange(200)
            if rng.random() < 0.3:
                tree.delete(key)
                want.pop(key, None)
            else:
                tree.put(key, step)
                want[key] = step
            key = rng.randrange(200)
            assert tree.get(key) == want.get(key)
            if step % 100 == 0:
                for i, run in enumerate(tree.levels):
                    assert len(run) <= limit * grow ** (i + 1)
                    assert [k for k, _ in run] == sorted({k for k, _ in run})
        assert [tree.get(k) for k in range(200)] == [want.get(k) for k in range(200)]


def test_larger_steps_copy_more_and_need_fewer_levels():
    trees = {grow: Tree(20, grow) for grow in (4, 20)}
    for tree in trees.values():
        for key in random.Random(3).sample(range(10**6), 10_000):
            tree.put(key, 0)
    assert trees[20].written > 1.3 * trees[4].written
    assert len(trees[20].levels) < len(trees[4].levels)
