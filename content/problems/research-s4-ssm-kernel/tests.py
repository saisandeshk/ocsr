import time

import numpy as np
from solution import by_filter, by_steps, kernel

rng = np.random.default_rng(0)
A, B, C = rng.uniform(-1, 1, size=6), rng.normal(size=6), rng.normal(size=6)


def test_two_steps_by_hand():
    a, b, c = np.array([0.5]), np.array([2.0]), np.array([3.0])
    # The state is 2, then 1 + 10
    np.testing.assert_allclose(by_steps(a, b, c, np.array([1.0, 5.0])), [6, 33])


def test_the_filter_holds_the_powers():
    np.testing.assert_allclose(
        kernel(np.array([0.5]), np.array([2.0]), np.array([3.0]), 4), [6, 3, 1.5, 0.75]
    )
    np.testing.assert_allclose(
        kernel(np.array([-1.0, 0.0]), np.ones(2), np.ones(2), 3), [2, -1, 1]
    )


def test_a_single_one_shows_the_filter():
    x = np.zeros(20)
    x[0] = 1.0
    np.testing.assert_allclose(by_steps(A, B, C, x), kernel(A, B, C, 20))


def test_both_ways_give_the_same():
    for T in (1, 2, 7, 64, 333):
        x = rng.normal(size=T)
        got = by_filter(A, B, C, x)
        assert got.shape == (T,)
        np.testing.assert_allclose(got, by_steps(A, B, C, x), atol=1e-6)


def test_a_slow_filter_does_not_come_around():
    a, b, c = np.array([1.0, 0.999]), np.ones(2), np.ones(2)
    x = np.zeros(50)
    x[-1] = 100.0
    np.testing.assert_allclose(by_filter(a, b, c, x)[:-1], 0, atol=1e-9)


def test_later_inputs_never_change_earlier_outputs():
    x = rng.normal(size=40)
    changed = x.copy()
    changed[25:] += 10
    np.testing.assert_allclose(
        by_filter(A, B, C, x)[:25], by_filter(A, B, C, changed)[:25], atol=1e-9
    )


def test_a_long_text_takes_no_loop():
    a, b, c = rng.uniform(0, 1, size=16), rng.normal(size=16), rng.normal(size=16)
    x = rng.normal(size=200_000)
    begin = time.thread_time()
    y = by_filter(a, b, c, x)
    assert time.thread_time() - begin < 1.5
    np.testing.assert_allclose(y[:300], by_steps(a, b, c, x[:300]), atol=1e-6)


def test_the_input_is_not_changed():
    x = rng.normal(size=9)
    before = x.copy()
    by_steps(A, B, C, x)
    by_filter(A, B, C, x)
    np.testing.assert_array_equal(x, before)
