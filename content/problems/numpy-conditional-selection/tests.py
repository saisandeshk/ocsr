import numpy as np

from _load import load_solution

forward_fill = load_solution(__file__).forward_fill

nan = np.nan


def same(got, want):
    return np.array_equal(got, np.array(want, dtype=float), equal_nan=True)


def slow(x, limit):
    out, last, age = [], nan, 0
    for v in x:
        last, age = (last, age + 1) if np.isnan(v) else (v, 0)
        out.append(last if limit is None or age <= limit else nan)
    return out


def test_a_gap_takes_the_value_before_it():
    assert same(forward_fill(np.array([1.0, nan, 3.0])), [1, 1, 3])


def test_a_long_gap():
    assert same(
        forward_fill(np.array([1.0, nan, nan, nan, 5.0, nan])), [1, 1, 1, 1, 5, 5]
    )


def test_a_gap_at_the_beginning_stays():
    assert same(forward_fill(np.array([nan, nan, 2.0, nan])), [nan, nan, 2, 2])


def test_no_gaps_and_only_gaps():
    assert same(forward_fill(np.array([1.0, 2.0])), [1, 2]) and same(
        forward_fill(np.array([nan, nan])), [nan, nan]
    )
    assert forward_fill(np.array([])).shape == (0,)


def test_a_value_is_carried_only_so_far():
    x = np.array([1.0, nan, nan, nan, 5.0, nan])
    assert same(forward_fill(x, limit=1), [1, 1, nan, nan, 5, 5])
    assert same(forward_fill(x, limit=2), [1, 1, 1, nan, 5, 5])


def test_a_limit_of_0_fills_nothing():
    x = np.array([1.0, nan, 3.0])
    assert same(forward_fill(x, limit=0), x)


def test_zero_and_numbers_below_are_values():
    assert same(forward_fill(np.array([0.0, nan, -1.0, nan])), [0, 0, -1, -1])


def test_it_agrees_with_going_through_one_by_one():
    rng = np.random.default_rng(0)
    for _ in range(100):
        x = np.where(rng.random(25) < 0.6, nan, rng.normal(size=25))
        for limit in (None, 0, 1, 3, 100):
            assert same(forward_fill(x, limit), slow(x, limit))


def test_a_million_numbers_need_no_loop():
    import time

    x = np.random.default_rng(1).normal(size=1_000_000)
    x[x > 0] = nan
    start = time.thread_time()
    forward_fill(x, limit=3)
    assert time.thread_time() - start < 0.5


def test_the_numbers_are_left_as_they_were():
    x = np.array([1.0, nan])
    forward_fill(x)[0] = 9
    assert x[0] == 1.0 and np.isnan(x[1])
