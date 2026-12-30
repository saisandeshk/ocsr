import math

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
own_queues, one_queue = mod.own_queues, mod.one_queue


def traffic(seed, count, load, cores=1):
    """Requests that come at random, with a mean work of 1."""
    rng = np.random.default_rng(seed)
    arrive = np.cumsum(rng.exponential(1 / (load * cores), size=count))
    return arrive, rng.exponential(1.0, size=count), rng.integers(cores, size=count)


def first_come(arrive, work, cores):
    """One queue without pieces: each request takes the core that is free first."""
    free, done = np.zeros(cores), []
    for time, need in zip(arrive, work):
        c = free.argmin()
        free[c] = max(time, free[c]) + need
        done.append(free[c])
    return np.array(done)


def test_a_core_does_one_request_after_the_other():
    done = own_queues(np.array([0.0, 1, 10]), np.array([3.0, 2, 1]), np.zeros(3, int))
    assert np.allclose(done, [3, 5, 11])


def test_a_request_waits_only_in_its_own_queue():
    arrive, work = np.array([0.0, 1, 2, 3]), np.array([9.0, 1, 1, 1])
    done = own_queues(arrive, work, np.array([4, 7, 4, 7]))
    assert np.allclose(done, [9, 2, 10, 4])


def test_the_next_free_core_takes_from_the_common_queue():
    arrive, work = np.array([0.0, 1, 2, 3]), np.array([9.0, 1, 1, 1])
    assert np.allclose(one_queue(arrive, work, 2), [9, 2, 3, 4])
    assert np.allclose(one_queue(arrive, work, 1), [9, 10, 11, 12])


def test_a_long_request_is_put_back_after_its_piece():
    # One core: 0 runs from 0 to 2, 1 from 2 to 3, and 0 goes on.
    arrive, work = np.array([0.0, 1]), np.array([5.0, 1])
    assert np.allclose(one_queue(arrive, work, 1, piece=2), [6, 3])
    assert np.allclose(one_queue(arrive, work, 1, piece=10), [5, 6])


def test_who_comes_at_the_same_moment_stands_before_who_is_put_back():
    arrive, work = np.array([0.0, 2]), np.array([4.0, 3])
    assert np.allclose(one_queue(arrive, work, 1, piece=2), [6, 7])


def test_those_put_back_together_keep_the_order_in_which_they_began():
    arrive, work = np.zeros(4), np.array([4.0, 2.5, 1, 1])
    # At 2, both cores are free again: 2 and 3 run, then 0, then 1.
    assert np.allclose(one_queue(arrive, work, 2, piece=2), [5, 3.5, 3, 3])
    # The turns: 0 and 1, then 2 and 0, 1 and 2, 0 and 1, and 2 alone.
    assert np.allclose(one_queue(np.zeros(3), np.full(3, 3.0), 2, piece=1), [4, 4, 5])


def test_without_pieces_it_agrees_with_a_simpler_way():
    for cores in (1, 3, 8):
        arrive, work, _ = traffic(cores, 2000, 0.9, cores)
        want = first_come(arrive, work, cores)
        assert np.allclose(one_queue(arrive, work, cores), want)


def test_one_core_makes_both_ways_the_same():
    arrive, work, core = traffic(1, 1000, 0.8)
    assert np.allclose(own_queues(arrive, work, core), one_queue(arrive, work, 1))


def test_the_mean_time_agrees_with_the_theory_of_queues():
    # Random arrivals and random work at half load: 1 / (1 - 0.5) = 2 for each core.
    arrive, work, core = traffic(2, 40000, 0.5, cores=4)
    mean = (own_queues(arrive, work, core) - arrive).mean()
    assert math.isclose(mean, 2, rel_tol=0.06)
    # One queue for four cores: the formula of Erlang.
    offered = 4 * 0.5
    waits = offered**4 / math.factorial(4) / 0.5
    waits /= waits + sum(offered**k / math.factorial(k) for k in range(4))
    want = 1 + waits / (4 * 0.5)
    mean = (one_queue(arrive, work, 4) - arrive).mean()
    assert math.isclose(mean, want, rel_tol=0.04)


def test_pieces_do_not_change_the_work_that_is_done():
    arrive, work, _ = traffic(3, 500, 0.9)
    whole, cut = one_queue(arrive, work, 1), one_queue(arrive, work, 1, piece=0.3)
    # A core is never idle while somebody waits, so the last end is the same.
    assert math.isclose(whole.max(), cut.max())
    assert (cut >= arrive + work - 1e-9).all()


def test_pieces_save_the_short_ones_from_the_long_ones():
    arrive = np.arange(200.0)
    work = np.where(np.arange(200) % 50 == 0, 30.0, 0.2)
    short = work < 1
    whole = (one_queue(arrive, work, 1) - arrive)[short].max()
    cut = (one_queue(arrive, work, 1, piece=1) - arrive)[short].max()
    assert whole > 29 and cut < 3


def test_no_requests_and_nothing_that_is_changed():
    none = np.zeros(0)
    assert own_queues(none, none, none).shape == one_queue(none, none, 2).shape == (0,)
    data = traffic(4, 20, 0.5, 2)
    before = [x.copy() for x in data]
    own_queues(*data)
    one_queue(*data[:2], 2, piece=0.1)
    assert all(np.array_equal(x, old) for x, old in zip(data, before))
