import random
from itertools import product

import pytest

from _load import load_solution

mod = load_solution(__file__)
Store, Down, Unavailable = mod.Store, mod.Down, mod.Unavailable


class Node:
    def __init__(self):
        self.up, self.pairs, self.calls, self.dies = True, {}, [], False

    def get(self, key):
        self.calls.append("get")
        if not self.up:
            raise Down
        if self.dies:
            self.up = False
        return self.pairs.get(key, (0, None))

    def put(self, key, version, value):
        self.calls.append("put")
        if not self.up:
            raise Down
        if version > self.pairs.get(key, (0, None))[0]:
            self.pairs[key] = version, value


def world(n=3, w=2, r=2):
    nodes = [Node() for _ in range(n)]
    return nodes, Store(nodes, w, r)


def switch(nodes, up):
    for node, on in zip(nodes, up):
        node.up = bool(on)


def test_a_write_goes_to_everybody():
    nodes, store = world()
    store.put("k", 3, "v")
    assert all(node.pairs == {"k": (3, "v")} for node in nodes)
    assert store.get("k") == (3, "v") and store.get("other") == (0, None)


def test_a_read_asks_no_more_than_it_needs():
    nodes, store = world(4, 3, 2)
    store.put("k", 1, "v")
    nodes[1].up = False
    for node in nodes:
        node.calls.clear()
    assert store.get("k") == (1, "v")
    assert [len(node.calls) for node in nodes] == [1, 1, 1, 0]


def test_too_few_answers():
    nodes, store = world()
    switch(nodes, (1, 0, 0))
    with pytest.raises(Unavailable):
        store.get("k")
    with pytest.raises(Unavailable):
        store.put("k", 1, "v")
    # What was taken stays, and the notes are there.
    assert nodes[0].pairs == {"k": (1, "v")}
    switch(nodes, (1, 1, 1))
    store.deliver()
    assert nodes[1].pairs == nodes[2].pairs == {"k": (1, "v")}


def test_an_old_answer_is_repaired():
    nodes, store = world(3, 2, 3)
    nodes[0].pairs, nodes[1].pairs = {"k": (4, "old")}, {"k": (6, "new")}
    assert store.get("k") == (6, "new")
    assert all(node.pairs == {"k": (6, "new")} for node in nodes)
    assert [node.calls.count("put") for node in nodes] == [1, 0, 1]


def test_values_that_cannot_be_compared():
    nodes, store = world()
    nodes[0].pairs = {"k": (2, {"a": 1})}
    nodes[1].pairs = {"k": (2, {"a": 1})}
    assert store.get("k") == (2, {"a": 1})


def test_a_node_that_dies_before_its_repair():
    nodes, store = world()
    nodes[0].pairs, nodes[1].pairs = {"k": (1, "old")}, {"k": (2, "new")}
    nodes[0].dies = True
    assert store.get("k") == (2, "new") and not nodes[0].up


def test_a_dead_node_does_not_keep_the_next_one_from_its_repair():
    nodes, store = world(3, 2, 3)
    nodes[0].dies, nodes[2].pairs = True, {"k": (2, "new")}
    assert store.get("k") == (2, "new") and not nodes[0].up
    assert nodes[1].pairs == {"k": (2, "new")}


def test_a_node_that_is_still_down_does_not_hold_up_the_notes_of_others():
    nodes, store = world(3, 1, 1)
    switch(nodes, (0, 0, 1))
    store.put("k", 1, "v")
    switch(nodes, (0, 1, 1))
    store.deliver()
    assert nodes[1].pairs == {"k": (1, "v")}


def test_notes_wait_for_their_node():
    nodes, store = world()
    nodes[2].up = False
    store.put("k", 1, "a")
    store.put("k", 2, "b")
    store.put("m", 1, "c")
    store.deliver()
    assert nodes[2].pairs == {}
    nodes[2].up = True
    for node in nodes:
        node.calls.clear()
    store.deliver()
    assert nodes[2].pairs == {"k": (2, "b"), "m": (1, "c")}
    assert nodes[0].calls == nodes[1].calls == []
    nodes[2].calls.clear()
    store.deliver()
    assert nodes[2].calls == []


def test_an_old_note_never_replaces_a_newer_value():
    nodes, store = world()
    nodes[2].up = False
    store.put("k", 1, "a")
    nodes[2].up = True
    store.put("k", 2, "b")
    store.deliver()
    assert nodes[2].pairs == {"k": (2, "b")}
    nodes[2].up = False
    store.put("k", 9, "z")
    store.put("k", 5, "y")
    nodes[2].up = True
    store.deliver()
    assert nodes[2].pairs == {"k": (9, "z")}


def test_every_pattern_of_failures():
    """After a write that succeeded, a read that succeeds finds it,
    exactly if w + r > n."""
    for n in (1, 2, 3, 4):
        for w, r in product(range(1, n + 1), repeat=2):
            missed = False
            for one, two in product(product((0, 1), repeat=n), repeat=2):
                nodes, store = world(n, w, r)
                store.put("k", 1, "old")
                switch(nodes, one)
                if sum(one) < w:
                    with pytest.raises(Unavailable):
                        store.put("k", 2, "new")
                    continue
                store.put("k", 2, "new")
                switch(nodes, two)
                if sum(two) >= r:
                    missed |= store.get("k") != (2, "new")
            assert missed == (w + r <= n)


def test_all_copies_are_equal_in_the_end():
    rng = random.Random(6)
    for _ in range(30):
        nodes, store = world(5, 1, 1)
        newest = {}
        for version in range(1, 80):
            switch(nodes, [rng.random() < 0.7 for _ in nodes])
            key = rng.choice("abc")
            if rng.random() < 0.2:
                store.deliver()
                continue
            try:
                store.put(key, version, version * 10)
            except Unavailable:
                pass
            newest[key] = version, version * 10
        switch(nodes, [1] * 5)
        store.deliver()
        assert all(node.pairs == newest for node in nodes)
