import math

import numpy as np

from _load import load_solution

_module = load_solution(__file__)
length = _module.length
direction = _module.direction


def test_three_four_five():
    got = length(np.array([3.0, -4.0]))
    assert np.isclose(got, 5, rtol=1e-15) and isinstance(got, float)
    assert np.allclose(direction(np.array([3.0, -4.0])), [0.6, -0.8])
    assert np.allclose(direction(np.array([3.0, 0.0, -4.0])), [0.6, 0, -0.8])


def test_a_vector_of_zeros():
    assert length(np.zeros(3)) == 0 and np.array_equal(
        direction(np.zeros(3)), [0, 0, 0]
    )


def test_negative_numbers_count_as_much_as_positive_ones():
    for x in ([-3.0, -4.0], [3e-9, -4e200]):
        x = np.array(x)
        assert math.isclose(length(x), 5 if x[0] == -3 else 4e200, rel_tol=1e-12), x
    assert np.allclose(direction(np.array([-3.0, -4.0])), [-0.6, -0.8])


def test_squares_that_are_too_large():
    for size in (1e160, 1e200, 1e300):
        x = size * np.array([2.0, 3.0, 6.0])
        assert math.isclose(length(x), 7 * size, rel_tol=1e-12), size
        assert np.allclose(direction(x), [2 / 7, 3 / 7, 6 / 7], rtol=1e-12), size


def test_squares_that_are_too_small():
    for size in (1e-160, 1e-200, 1e-300):
        x = size * np.array([2.0, -3.0, 6.0])
        assert math.isclose(length(x), 7 * size, rel_tol=1e-12), size
        assert np.allclose(direction(x), [2 / 7, -3 / 7, 6 / 7], rtol=1e-12), size


def test_agrees_with_numpy_for_ordinary_numbers():
    for N in (1, 2, 50, 1000):
        x = np.random.default_rng(N).normal(size=N)
        assert math.isclose(length(x), np.linalg.norm(x), rel_tol=1e-12), N
        assert np.allclose(direction(x), x / np.linalg.norm(x)), N


def test_large_and_small_entries_together():
    assert math.isclose(length(np.array([1e200, 1e-200, 0.0])), 1e200, rel_tol=1e-12)
    assert math.isclose(length(np.full(10_000, 1e200)), 1e202, rel_tol=1e-12)


def test_whole_numbers_whose_squares_overflow():
    x = np.array([3 * 10**9, 4 * 10**9, 12 * 10**9])
    assert math.isclose(length(x), 13e9, rel_tol=1e-12) and np.allclose(
        direction(x), [3 / 13, 4 / 13, 12 / 13]
    )


def test_numbers_in_sixteen_bits():
    x = np.array([300, -400], dtype=np.float16)
    assert math.isclose(length(x), 500, rel_tol=1e-3) and np.allclose(
        direction(x), [0.6, -0.8], atol=1e-3
    )


def test_the_vector_stays_as_it_was():
    x = np.array([3.0, 4.0])
    length(x)
    direction(x)
    assert x.tolist() == [3, 4]
