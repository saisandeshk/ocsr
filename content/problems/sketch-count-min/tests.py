import math
import random
import time
from collections import Counter

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
Sketch, heaviest, column = mod.Sketch, mod.heaviest, mod.column


def filled(items, width, depth):
    sketch = Sketch(width, depth)
    for item in items:
        sketch.add(item)
    return sketch


def test_each_row_counts_every_item_once():
    sketch = Sketch(50, 4)
    assert sketch.table.shape == (4, 50) and sketch.count("x") == 0
    sketch.add("x")
    sketch.add("y", 5)
    assert sketch.table.sum(axis=1).tolist() == [6] * 4
    for row in range(4):
        assert sketch.table[row, column("y", row, 50)] >= 5
    assert sketch.count("y") == 5 and sketch.count("x") == 1


def test_the_smallest_field_is_the_estimate():
    items = [f"i{i}" for i in range(40)]
    sketch = Sketch(7, 3)
    for n, item in enumerate(items, 1):
        sketch.add(item, n)
    for item in items + ["never seen"]:
        fields = [
            sum(
                n
                for n, other in enumerate(items, 1)
                if column(other, r, 7) == column(item, r, 7)
            )
            for r in range(3)
        ]
        assert sketch.count(item) == min(fields)


def test_never_too_small_and_seldom_much_too_large():
    rng = random.Random(1)
    items = [int(rng.paretovariate(0.8)) for _ in range(8000)]
    true = Counter(items)
    width, depth = 272, 4
    sketch = filled(items, width, depth)
    excess = [sketch.count(item) - n for item, n in true.items()]
    assert min(excess) >= 0
    bad = sum(e > math.e * len(items) / width for e in excess)
    assert bad / len(true) <= math.exp(-depth)


def test_two_sketches_together():
    a, b = filled("the cat and the dog".split(), 9, 3), filled("the end".split(), 9, 3)
    before = a.table.copy()
    both = a.merge(b)
    assert (
        both.table.tolist()
        == filled("the cat and the dog the end".split(), 9, 3).table.tolist()
    )
    both.add("more")
    assert (a.table == before).all() and b.table.sum() == 2 * 3


def test_the_most_frequent_items_are_found():
    rng = random.Random(2)
    stream = [f"rare {rng.randrange(5000)}" for _ in range(6000)]
    for n, name in ((400, "a"), (300, "b"), (200, "c"), (100, "d")):
        stream += [name] * n
    rng.shuffle(stream)
    sketch = Sketch(600, 4)
    top = heaviest(stream, 4, sketch)
    assert [item for _, item in top] == ["a", "b", "c", "d"]
    assert all(0 <= n - t <= 60 for (n, _), t in zip(top, (400, 300, 200, 100)))
    assert sketch.table.sum() == len(stream) * 4


def test_a_late_item_can_still_get_to_the_top():
    stream = ["a"] * 3 + ["b"] * 2 + ["c"] * 5
    assert heaviest(stream, 2, Sketch(1000, 5)) == [(5, "c"), (3, "a")]
    assert heaviest(["x", "y", "x"], 9, Sketch(1000, 5)) == [(2, "x"), (1, "y")]
    assert heaviest([], 3, Sketch(10, 2)) == []


def test_an_equal_number_does_not_push_anybody_out():
    assert heaviest(["a", "b"], 1, Sketch(1000, 5)) == [(1, "a")]
    assert heaviest(["a", "a", "b", "b"], 1, Sketch(1000, 5)) == [(2, "a")]


def test_the_rule_with_every_step_written_out():
    rng = random.Random(3)
    for _ in range(300):
        k, stream = (
            rng.randint(1, 4),
            [rng.randrange(8) for _ in range(rng.randint(1, 40))],
        )
        sketch, stored = Sketch(20, 3), {}
        for item in stream:
            sketch.add(item)
            n = sketch.count(item)
            if item in stored or len(stored) < k:
                stored[item] = n
            elif n > min(stored.values()):
                del stored[min(stored, key=stored.get)]
                stored[item] = n
        found = heaviest(stream, k, Sketch(20, 3))
        assert [n for n, _ in found] == sorted(stored.values(), reverse=True)


def test_a_long_stream():
    stream = (np.random.default_rng(4).zipf(1.2, 30_000) % 10_000).tolist()
    began = time.thread_time()
    top = heaviest(stream, 10, Sketch(500, 4))
    assert time.thread_time() - began < 2
    assert top[0][1] == 1
