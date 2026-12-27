import random
import time

import pytest

from _load import load_solution

LruPool = load_solution(__file__).LruPool


def pool_with_log(places):
    """A pool, and the list of the pages that were loaded."""
    log = []
    return LruPool(places, lambda page: log.append(page) or f"content of {page}"), log


def test_a_page_is_loaded_once():
    pool, log = pool_with_log(2)
    assert [pool.read("a"), pool.read("a"), pool.read("a")] == ["content of a"] * 3
    assert log == ["a"] and (pool.hits, pool.misses) == (2, 1)


def test_the_page_that_was_not_used_for_the_longest_time_goes():
    pool, log = pool_with_log(2)
    for page in "abc":  # a goes
        pool.read(page)
    for page in "cba":  # c and b are there, a is not
        pool.read(page)
    assert log == list("abca")


def test_a_hit_makes_a_page_recent():
    pool, log = pool_with_log(2)
    for page in "abacab":  # c pushes b out, not a
        pool.read(page)
    assert log == list("abcb") and (pool.hits, pool.misses) == (2, 4)


def test_a_single_place_keeps_the_last_page():
    pool, log = pool_with_log(1)
    for page in [1, 1, 2, 2, 1]:
        pool.read(page)
    assert log == [1, 2, 1]


def test_a_circle_that_is_one_page_too_long_never_hits():
    pool, _ = pool_with_log(4)
    for page in [0, 1, 2, 3, 4] * 20:
        pool.read(page)
    assert (pool.hits, pool.misses) == (0, 100)


def test_an_empty_content_is_kept_as_well():
    loaded = []
    pool = LruPool(2, lambda page: loaded.append(page))  # returns None
    assert pool.read(5) is None and pool.read(5) is None and loaded == [5]


def test_an_error_while_loading_costs_no_page():
    def load(page):
        if page == "broken":
            raise OSError("the disk does not answer")
        loaded.append(page)

    loaded = []
    pool = LruPool(2, load)
    pool.read("a"), pool.read("b")
    with pytest.raises(OSError):
        pool.read("broken")
    pool.read("a"), pool.read("b")
    assert loaded == ["a", "b"]


def test_it_agrees_with_looking_back_through_all_reads():
    rng = random.Random(0)
    pool, log = pool_with_log(5)
    reads, missed = [], []
    for _ in range(3000):
        page = min(rng.randrange(12), rng.randrange(12))
        recent = []  # the last five different pages before this read
        for p in reversed(reads[-200:]):
            if p not in recent:
                recent.append(p)
        if page not in recent[:5]:
            missed.append(page)
        pool.read(page)
        reads.append(page)
    assert log == missed and pool.hits == 3000 - len(missed)


def test_a_large_pool_is_as_quick_as_a_small_one():
    pool, _ = pool_with_log(10_000)
    rng = random.Random(1)
    first = [("orders", number) for number in range(10_000)]
    again = [("orders", rng.randrange(10_000)) for _ in range(60_000)]
    began = time.perf_counter()
    for page in [*first, *again]:
        pool.read(page)
    assert time.perf_counter() - began < 1, "does every read search through all pages?"
    assert pool.hits == 60_000
