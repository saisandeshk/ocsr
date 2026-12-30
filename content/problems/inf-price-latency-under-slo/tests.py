import math
import time

import numpy as np

from _load import load_solution

servers = load_solution(__file__).servers


def test_the_need_is_rounded_up():
    assert servers(
        np.array([0, 1, 70, 71, 140]), each=100, target=0.7, patience=1
    ).tolist() == [1, 1, 1, 2, 2]


def test_a_rise_is_followed_at_once():
    assert servers(np.array([10, 10, 95]), 10, 1.0, patience=5).tolist() == [1, 1, 10]


def test_a_fall_is_believed_after_a_while():
    got = servers(np.array([50, 10, 10, 10, 10]), 10, 1.0, patience=3)
    assert got.tolist() == [5, 5, 5, 1, 1]


def test_it_goes_down_step_by_step():
    got = servers(np.array([50, 30, 20, 10, 10, 10]), 10, 1.0, patience=2)
    assert got.tolist() == [5, 5, 3, 2, 1, 1]


def test_there_are_always_a_few():
    assert servers(np.array([0, 0]), 10, 0.5, patience=2, least=2).tolist() == [2, 2]


def test_a_load_that_fits_exactly_needs_no_extra_server():
    for n in range(1, 60):
        for each, target in ((50, 0.7), (30, 0.1), (0.3, 0.9)):
            assert servers(np.array([n * each * target]), each, target, 1).tolist() == [
                n
            ], (n, each, target)


def test_the_tolerance_is_a_share_of_the_load():
    # Too much by a share of 1e-10, and then by one of 1e-8.
    assert servers(np.array([1000 * (1 + 1e-10)]), 1, 1.0, 1).tolist() == [1000]
    assert servers(np.array([1000 * (1 + 1e-8)]), 1, 1.0, 1).tolist() == [1001]


def test_it_agrees_with_looking_at_every_window():
    rng = np.random.default_rng(0)
    load = rng.uniform(0, 500, 400)
    for patience in (1, 2, 7, 60, 1000):
        need = [max(math.ceil(x / 28 - 1e-9), 1) for x in load]
        want = [max(need[max(t - patience + 1, 0) : t + 1]) for t in range(400)]
        got = servers(load, 40, 0.7, patience)
        assert np.issubdtype(got.dtype, np.integer) and got.tolist() == want


def test_a_long_window_costs_no_more_than_a_short_one():
    load = np.random.default_rng(1).uniform(0, 500, 200_000)
    began = time.thread_time()
    servers(load, 40, 0.7, patience=50_000)
    assert time.thread_time() - began < 3


def test_the_load_is_not_changed():
    load = np.array([5.0, 50.0])
    servers(load, 10, 0.5, 2)
    assert load.tolist() == [5, 50] and servers(np.array([]), 10, 0.5, 2).shape == (0,)
