import random
import time
from collections import Counter
from itertools import combinations
from math import comb

import pytest

from _load import load_solution

mod = load_solution(__file__)
workers_of, affected = mod.workers_of, mod.affected


def test_a_selection_has_different_workers():
    for i in range(50):
        chosen = workers_of(f"c{i}", 9, 4)
        assert len(set(chosen)) == 4 and chosen == sorted(chosen)
        assert 0 <= chosen[0] and chosen[-1] < 9
    assert workers_of("x", 6, 6) == [0, 1, 2, 3, 4, 5]


def test_the_same_customer_always_gets_the_same(monkeypatch):
    def no_hash(_):
        raise AssertionError("hash() gives different numbers in each run")

    monkeypatch.setattr(mod, "hash", no_hash, raising=False)
    first = [workers_of(f"c{i}", 50, 5) for i in range(20)]
    random.random()
    assert first == [workers_of(f"c{i}", 50, 5) for i in range(20)]
    assert len(set(map(tuple, first))) == 20


def test_all_selections_are_equally_likely():
    counts = Counter(tuple(workers_of(f"customer {i}", 5, 2)) for i in range(6000))
    assert len(counts) == 10
    assert min(counts.values()) > 480 and max(counts.values()) < 720


def test_one_bad_customer():
    assert affected(20, 3, 1, 1) == pytest.approx(1 / comb(20, 3))
    # All three are needed, so one shared worker is enough.
    assert affected(20, 3, 3, 1) == pytest.approx(1 - comb(17, 3) / comb(20, 3))


def test_nobody_is_bad_or_everybody_shares_everything():
    assert affected(10, 3, 3, 0) == 0
    assert affected(4, 4, 1, 1) == pytest.approx(1)
    assert affected(10, 1, 1, 2) == pytest.approx(0.19)


def test_all_selections_of_two_bad_customers():
    n, k = 6, 3
    every = [set(c) for c in combinations(range(n), k)]
    for needed in (1, 2, 3):
        hit = sum(k - len({0, 1, 2} & (a | b)) < needed for a in every for b in every)
        assert affected(n, k, needed, 2) == pytest.approx(hit / len(every) ** 2)


def test_many_bad_customers_against_dice():
    rng = random.Random(2)
    n, k, needed, bad, runs = 30, 4, 2, 6, 6000
    hit = 0
    for _ in range(runs):
        dead = {w for _ in range(bad) for w in rng.sample(range(n), k)}
        hit += sum(w not in dead for w in rng.sample(range(n), k)) < needed
    assert affected(n, k, needed, bad) == pytest.approx(hit / runs, abs=0.025)


def test_large_numbers_stay_exact_and_quick():
    began = time.thread_time()
    assert affected(200, 5, 1, 1) == pytest.approx(1 / comb(200, 5))
    values = [affected(200, 8, 2, bad) for bad in (1, 10, 50)]
    assert 0 < values[0] < values[1] < values[2] < 1
    assert time.thread_time() - began < 1.5
