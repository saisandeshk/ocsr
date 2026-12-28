import math

import numpy as np

from _load import load_solution

serve = load_solution(__file__).serve


def test_a_lonely_request_does_not_wait():
    finished, sizes = serve(np.array([5.0, 100.0]), 20, 1, 32)
    assert finished.tolist() == [26, 121] and sizes == [1, 1]


def test_those_who_come_during_a_call_go_together():
    finished, sizes = serve(np.array([0.0, 1.0, 2.0, 20.0, 30.0]), 20, 1, 32)
    # The first call ends at 21 and takes three with it, until 44.
    # Then the last one goes alone.
    assert sizes == [1, 3, 1] and finished.tolist() == [21, 44, 44, 44, 65]


def test_whoever_comes_just_in_time_is_taken():
    finished, sizes = serve(np.array([0.0, 21.0, 21.0]), 20, 1, 32)
    assert sizes == [1, 2] and finished.tolist() == [21, 43, 43]


def test_the_limit_is_kept_and_the_order_too():
    finished, sizes = serve(np.zeros(7), 10, 1, 3)
    assert sizes == [3, 3, 1] and finished.tolist() == [13, 13, 13, 26, 26, 26, 37]


def test_one_by_one_is_a_plain_queue():
    rng = np.random.default_rng(0)
    arrivals = np.cumsum(rng.exponential(5, 300))
    finished, sizes = serve(arrivals, 3, 1, 1)
    free, want = 0.0, []
    for t in arrivals:
        free = max(free, t) + 4
        want.append(free)
    assert np.allclose(finished, want) and sizes == [1] * 300


def test_every_request_is_done_once_and_after_it_came():
    arrivals = np.cumsum(np.random.default_rng(1).exponential(3, 500))
    finished, sizes = serve(arrivals, 20, 1, 16)
    assert (
        sum(sizes) == 500
        and max(sizes) <= 16
        and np.all(finished >= arrivals + 21 - 1e-9)
    )
    assert np.all(np.diff(finished) >= 0)


def test_the_batches_find_their_size():
    arrivals = np.cumsum(np.random.default_rng(2).exponential(10, 40_000))
    _, sizes = serve(arrivals, 20, 1, 1000)
    # n = (a / 10) / (1 - b / 10) = 2.2, plus the times when nobody was waiting.
    busy = np.mean(sizes)
    assert 2.0 < busy < 2.6
    _, sizes = serve(arrivals / 2, 20, 1, 1000)
    assert math.isclose(np.mean(sizes), 5, rel_tol=0.1)


def test_no_requests_need_no_batches():
    finished, sizes = serve(np.array([]), 20, 1, 4)
    assert finished.shape == (0,) and sizes == []
