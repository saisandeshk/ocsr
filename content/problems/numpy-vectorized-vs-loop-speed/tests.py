import time

import numpy as np

from _load import load_solution

moving_average = load_solution(__file__).moving_average


def slow(x, window):
    return np.array(
        [sum(x[i : i + window]) / window for i in range(len(x) - window + 1)]
    )


def test_windows_of_three():
    assert np.allclose(
        moving_average(np.array([3.0, 1.0, 4.0, 1.0, 5.0, 9.0]), 3),
        [8 / 3, 2, 10 / 3, 5],
    )


def test_a_window_of_one_changes_nothing():
    x = np.array([3.0, -1.0, 4.0])
    assert np.allclose(moving_average(x, 1), x)


def test_one_window_over_everything():
    got = moving_average(np.array([1.0, 2.0, 6.0]), 3)
    assert got.shape == (1,) and np.allclose(got, [3.0])


def test_it_agrees_with_the_slow_way():
    rng = np.random.default_rng(0)
    for n in (1, 2, 7, 40):
        x = rng.normal(size=n)
        for window in range(1, n + 1):
            got = moving_average(x, window)
            assert got.shape == (n - window + 1,) and np.allclose(got, slow(x, window))


def test_whole_numbers_do_not_run_over():
    # In 8 bits, 100 + 100 is -56.
    assert np.allclose(
        moving_average(np.array([100, 100, 100], dtype=np.int8), 2), [100, 100]
    )


def test_a_million_numbers_and_a_wide_window():
    x = np.random.default_rng(1).normal(size=1_000_000)
    start = time.thread_time()
    got = moving_average(x, 1000)
    took = time.thread_time() - start
    assert np.isclose(got[-1], x[-1000:].mean()) and took < 0.5, f"{took:.2f} seconds"


def test_the_numbers_are_left_as_they_were():
    x = np.array([1.0, 2.0, 3.0])
    moving_average(x, 2)
    assert np.array_equal(x, [1.0, 2.0, 3.0])
