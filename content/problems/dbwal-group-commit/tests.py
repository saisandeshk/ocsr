import time

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
one_by_one, grouped = mod.one_by_one, mod.grouped


def same(got, want):
    return np.shape(got) == np.shape(want) and np.allclose(got, want)


def slowly(arrive, flush, delay):
    """The same by a clock that goes on in steps of one."""
    waiting, done, flushes = [], np.zeros(len(arrive)), 0
    free_at, begin_at = 0, None
    for now in range(int(max(arrive)) + 100 * (flush + delay) + 100):
        waiting += [i for i, t in enumerate(arrive) if t == now]
        if now >= free_at and waiting and begin_at is None:
            begin_at = now + delay
        if begin_at == now:
            done[waiting] = free_at = now + flush
            waiting, begin_at, flushes = [], None, flushes + 1
    return done, flushes


def test_a_single_commit_takes_one_flush():
    assert same(one_by_one(np.array([5.0]), 2.0), [7.0])
    done, flushes = grouped(np.array([5.0]), 2.0)
    assert same(done, [7.0]) and flushes == 1


def test_one_by_one_everybody_waits_for_the_one_before():
    arrive = np.array([0.0, 0.5, 0.6, 10.0])
    assert same(one_by_one(arrive, 1.0), [1.0, 2.0, 3.0, 11.0])


def test_who_comes_during_a_flush_is_in_the_next_one():
    done, flushes = grouped(np.array([0.0, 0.5, 0.6, 10.0]), 1.0)
    assert same(done, [1.0, 2.0, 2.0, 11.0]) and flushes == 3


def test_who_comes_at_the_moment_of_the_beginning_is_in():
    done, flushes = grouped(np.array([0.0, 1.0, 1.0, 1.5]), 1.0)
    assert same(done, [1.0, 2.0, 2.0, 3.0]) and flushes == 3
    done, flushes = grouped(np.array([3.0, 3.0, 3.0]), 1.0)
    assert same(done, [4.0] * 3) and flushes == 1


def test_a_delay_collects_more():
    arrive = np.array([0.0, 0.5, 0.6, 3.0])
    done, flushes = grouped(arrive, 1.0, 0.5)
    # Begins at 0.5 and takes two. The next begins at 1.5 + 0.5.
    assert same(done, [1.5, 1.5, 3.0, 4.5]) and flushes == 3


def test_the_delay_begins_when_the_disk_is_free():
    done, flushes = grouped(np.array([0.0, 1.0, 5.5]), 5.0, 1.0)
    # The first two begin at 1 and end at 6. The third begins at 6 + 1.
    assert same(done, [6.0, 6.0, 12.0]) and flushes == 2


def test_nobody_comes_and_nothing_happens():
    done, flushes = grouped(np.array([]), 1.0)
    assert len(done) == 0 and flushes == 0 and len(one_by_one(np.array([]), 1.0)) == 0


def test_random_arrivals_agree_with_a_clock():
    rng = np.random.default_rng(0)
    for _ in range(30):
        arrive = np.sort(rng.integers(0, 60, size=rng.integers(1, 25)))
        flush, delay = int(rng.integers(1, 8)), int(rng.integers(0, 4))
        done, flushes = grouped(arrive, flush, delay)
        want, count = slowly(arrive, flush, delay)
        assert same(done, want) and flushes == count


def test_a_busy_disk_takes_a_flush_and_a_half():
    arrive = np.cumsum(np.random.default_rng(1).exponential(0.02, size=50_000))
    done, flushes = grouped(arrive, 1.0)
    assert abs(np.mean(done - arrive) - 1.5) < 0.03
    assert abs(50_000 / flushes - 50) < 2


def test_many_commits_are_done_quickly_and_nothing_changes():
    arrive = np.cumsum(np.random.default_rng(2).exponential(2.0, size=100_000))
    before, start = arrive.copy(), time.thread_time()
    alone, (done, flushes) = one_by_one(arrive, 1.0), grouped(arrive, 1.0)
    assert time.thread_time() - start < 4
    assert (arrive == before).all() and (done <= alone + 1e-9 + 1.0).all()
    # At half of what the disk can do, one by one takes 1.5 flushes as well.
    assert abs(np.mean(alone - arrive) - 1.5) < 0.05
