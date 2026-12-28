import math
from fractions import Fraction

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
windows, adaptive_avg_pool2d = mod.windows, mod.adaptive_avg_pool2d


def test_windows_side_by_side():
    assert [tuple(w) for w in windows(6, 3)] == [(0, 2), (2, 4), (4, 6)]
    assert [tuple(w) for w in windows(5, 1)] == [(0, 5)]


def test_windows_that_do_not_fit_evenly():
    assert [tuple(w) for w in windows(5, 3)] == [(0, 2), (1, 4), (3, 5)]
    assert [tuple(w) for w in windows(3, 4)] == [(0, 1), (0, 2), (1, 3), (2, 3)]


def test_the_borders_are_exact_for_every_size():
    for n in range(1, 40):
        for m in range(1, 40):
            want = [
                (math.floor(Fraction(i * n, m)), math.ceil(Fraction((i + 1) * n, m)))
                for i in range(m)
            ]
            assert [tuple(w) for w in windows(n, m)] == want
            assert {p for a, b in want for p in range(a, b)} == set(range(n))


def test_one_window_gives_the_mean_of_each_map():
    image = np.random.default_rng(0).normal(size=(3, 5, 8))
    got = adaptive_avg_pool2d(image)
    assert got.shape == (3, 1, 1) and np.allclose(got[:, 0, 0], image.mean(axis=(1, 2)))


def test_the_same_size_changes_nothing():
    image = np.random.default_rng(1).normal(size=(2, 4, 6))
    assert np.allclose(adaptive_avg_pool2d(image, (4, 6)), image)


def test_rows_and_columns_have_their_own_windows():
    image = np.arange(2 * 5 * 6).reshape(2, 5, 6)
    got = adaptive_avg_pool2d(image, (3, 2))
    assert got.shape == (2, 3, 2)
    for i, (a, b) in enumerate([(0, 2), (1, 4), (3, 5)]):
        for j, (c, d) in enumerate([(0, 3), (3, 6)]):
            assert np.allclose(got[:, i, j], image[:, a:b, c:d].mean(axis=(1, 2)))


def test_a_result_larger_than_the_image():
    got = adaptive_avg_pool2d(np.array([[[1.0, 3.0]]]), (2, 4))
    assert np.allclose(got, [[[1, 1, 3, 3]] * 2])
