import random
import time

import pytest

from _load import load_solution

mod = load_solution(__file__)
Tree, differences, digest, bucket = mod.Tree, mod.differences, mod.digest, mod.bucket


def slow_hash(items, depth, node):
    if node >= 2**depth:
        h = 0
        for key, value in items.items():
            if bucket(key, depth) == node - 2**depth:
                h ^= digest(key, value)
        return h
    return digest(
        slow_hash(items, depth, 2 * node), slow_hash(items, depth, 2 * node + 1)
    )


class Far:
    """The other side of the ocean, which counts what it is asked for."""

    def __init__(self, tree):
        self.tree, self.calls = tree, []

    def ask(self, nodes):
        self.calls.append(list(nodes))
        return [self.tree.hash(n) for n in nodes]


def test_the_hashes_are_those_of_the_description():
    items = {f"k{i}": i for i in range(20)}
    tree = Tree(3)
    for key, value in items.items():
        tree.put(key, value)
    assert [tree.hash(n) for n in range(1, 16)] == [
        slow_hash(items, 3, n) for n in range(1, 16)
    ]


def test_an_empty_tree_and_one_without_levels():
    assert Tree(0).hash(1) == 0 and Tree(1).hash(1) == digest(0, 0)
    a, b = Tree(0), Tree(0)
    assert differences(a, Far(b).ask) == []
    a.put("x", 1)
    assert a.hash(1) == digest("x", 1) and differences(a, Far(b).ask) == [0]


def test_only_the_content_counts_and_not_its_history():
    a, b = Tree(4), Tree(4)
    keys = [f"key {i}" for i in range(50)]
    for key in keys:
        a.put(key, 1)
        a.hash(1)
    for key in reversed(keys):
        b.put(key, "wrong")
        b.put(key, 1)
        b.put(key + "!", 1)
        b.hash(1)
        b.remove(key + "!")
    assert a.hash(1) == b.hash(1)
    with pytest.raises(KeyError):
        a.remove("nobody")
    a.remove(keys[0])
    assert a.hash(1) != b.hash(1)


def test_changes_are_seen_in_every_hash_above():
    rng = random.Random(1)
    tree, items = Tree(3), {}
    for _ in range(150):
        key = f"k{rng.randrange(25)}"
        if key in items and rng.random() < 0.4:
            tree.remove(key)
            del items[key]
        else:
            items[key] = rng.randrange(5)
            tree.put(key, items[key])
        node = rng.randrange(1, 16)
        assert tree.hash(node) == slow_hash(items, 3, node)


def test_equal_trees_are_compared_with_one_hash():
    a, b = Tree(8), Tree(8)
    for i in range(300):
        a.put(str(i), i)
        b.put(str(i), i)
    far = Far(b)
    assert differences(a, far.ask) == [] and far.calls == [[1]]


def test_the_way_to_a_few_differences_is_short():
    rng = random.Random(2)
    for k in (1, 2, 5):
        a, b = Tree(9), Tree(9)
        for i in range(2000):
            a.put(str(i), i)
            b.put(str(i), i)
        changed = [str(rng.randrange(3000)) for _ in range(k)]
        for key in changed:
            b.put(key, "changed")
        far = Far(b)
        want = sorted({bucket(key, 9) for key in changed})
        assert differences(a, far.ask) == want
        assert len(far.calls) <= 10
        assert sum(map(len, far.calls)) <= 1 + 2 * k * 9
        asked = {n for call in far.calls for n in call}
        assert all(n == 1 or a.hash(n // 2) != b.hash(n // 2) for n in asked)


def test_everything_is_different():
    a, b = Tree(4), Tree(4)
    for i in range(400):
        a.put(str(i), 1)
        b.put(str(i), 2)
    assert differences(a, Far(b).ask) == list(range(16))


def test_a_change_costs_only_the_way_to_the_root():
    tree = Tree(12)
    began = time.thread_time()
    for i in range(20_000):
        tree.put(f"k{i % 7000}", i)
        tree.hash(1)
    assert time.thread_time() - began < 2.5
