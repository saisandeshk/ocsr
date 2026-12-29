import random
from collections import deque

import pytest

from _load import load_solution

mod = load_solution(__file__)
Fifo, smallest_depth = mod.Fifo, mod.smallest_depth


def test_a_new_queue_is_empty_and_not_full():
    for depth in (1, 2, 8):
        fifo = Fifo(depth)
        assert fifo.empty() and not fifo.full()


def test_words_come_out_in_the_order_in_which_they_came():
    fifo = Fifo(4)
    assert [fifo.tick(w) for w in "abc"] == [(True, None)] * 3
    assert [fifo.tick(pop=True) for _ in range(4)] == [
        (False, "a"),
        (False, "b"),
        (False, "c"),
        (False, None),
    ]


def test_every_place_of_the_memory_can_be_used():
    fifo = Fifo(4)
    assert [fifo.tick(w)[0] for w in range(5)] == [True, True, True, True, False]
    assert fifo.full() and not fifo.empty()
    assert [fifo.tick(pop=True)[1] for _ in range(5)] == [0, 1, 2, 3, None]


def test_a_word_that_comes_is_not_there_at_the_same_tick():
    fifo = Fifo(2)
    assert fifo.tick("a", pop=True) == (True, None)
    assert fifo.tick("b", pop=True) == (True, "a")
    assert fifo.tick(pop=True) == (False, "b")


def test_a_full_queue_refuses_even_if_one_goes_at_the_same_tick():
    fifo = Fifo(2)
    fifo.tick("a"), fifo.tick("b")
    assert fifo.tick("c", pop=True) == (False, "a")
    assert not fifo.full()
    assert fifo.tick("d", pop=True) == (True, "b")
    assert fifo.tick(pop=True) == (False, "d")


def test_the_pointers_have_one_bit_more_than_the_memory_needs():
    fifo, seen = Fifo(4), set()
    for i in range(20):
        fifo.tick(i)
        seen.add((fifo.write, fifo.read))
        fifo.tick(pop=True)
        seen.add((fifo.write, fifo.read))
    assert {w for w, _ in seen} == {r for _, r in seen} == set(range(8))


def test_nothing_but_the_memory_and_the_pointers_is_remembered():
    fifo = Fifo(4)
    fifo.tick("a")
    assert set(vars(fifo)) == {"memory", "write", "read"}
    assert len(fifo.memory) == 4 and fifo.memory[0] == "a"


def test_random_traffic_agrees_with_a_plain_queue():
    rng = random.Random(0)
    for depth in (1, 2, 4, 16):
        fifo, plain = Fifo(depth), deque()
        for i in range(3000):
            busy = 0.8 if i // 200 % 2 else 0.3
            push = i if rng.random() < busy else None
            pop = rng.random() < 0.5
            want = push is not None and len(plain) < depth
            word = plain.popleft() if pop and plain else None
            if want:
                plain.append(push)
            assert fifo.tick(push, pop) == (want, word)
            assert fifo.empty() == (not plain) and fifo.full() == (len(plain) == depth)


def test_other_depths_are_refused():
    for depth in (0, 3, 6, 100, -4):
        with pytest.raises(ValueError):
            Fifo(depth)


def test_a_burst_needs_room_for_what_the_reader_leaves():
    # 32 words in a row, and the reader takes one at every fourth tick.
    pushes = [True] * 32 + [False] * 96
    pops = [t % 4 == 3 for t in range(128)]
    assert smallest_depth(pushes, pops) == 32
    # At all other ticks: 8 are left when the last word comes, and 8 places are full.
    assert smallest_depth(pushes, [not p for p in pops]) == 16


def test_a_steady_reader_needs_room_for_a_single_word_or_two():
    assert smallest_depth([True, False] * 20, [False, True] * 20) == 1
    assert smallest_depth([True] * 20, [True] * 20) == 2
    assert smallest_depth([False] * 5, [True] * 5) == 1
