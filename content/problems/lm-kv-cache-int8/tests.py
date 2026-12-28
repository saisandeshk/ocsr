import tracemalloc
import warnings

import numpy as np
import pytest

from _load import load_solution

ByteCache = load_solution(__file__).ByteCache


def filled(vectors, length=None):
    """A cache with these vectors, (tokens, heads, size)."""
    T, heads, size = vectors.shape
    cache = ByteCache(length or T, heads, size)
    for v in vectors:
        cache.append(v)
    return cache


def test_one_vector_by_hand():
    got = filled(np.array([[[127.0, -63.6, 0.4]]])).read()
    assert got.dtype == np.float32 and np.allclose(got, [[[127, -64, 0]]])


def test_the_heads_come_first_and_the_tokens_in_order():
    vectors = np.random.default_rng(0).normal(size=(5, 3, 8))
    got = filled(vectors, length=9).read()
    assert got.shape == (3, 5, 8) and np.allclose(
        got, vectors.transpose(1, 0, 2), atol=0.02
    )


def test_no_number_is_off_by_more_than_half_a_step():
    vectors = (
        np.random.default_rng(1).normal(size=(20, 2, 32))
        * np.geomspace(1e-3, 1e3, 20)[:, None, None]
    )
    step = np.abs(vectors).max(axis=2, keepdims=True) / 127
    assert np.all(
        np.abs(filled(vectors).read().transpose(1, 0, 2) - vectors) <= step * 0.501
    )


def test_a_huge_vector_does_not_harm_the_others():
    vectors = np.random.default_rng(2).normal(size=(6, 2, 16))
    wild = vectors.copy()
    wild[0, 1] *= 1e4
    a, b = filled(vectors).read(), filled(wild).read()
    assert np.array_equal(a[0], b[0]) and np.array_equal(a[1, 1:], b[1, 1:])


def test_the_memory_is_counted():
    assert ByteCache(100, 2, 64).nbytes == 100 * 2 * (64 + 4)


def test_an_empty_cache_can_be_read():
    assert ByteCache(4, 3, 5).read().shape == (3, 0, 5)


def test_a_full_cache_refuses_more():
    cache = filled(np.ones((3, 1, 4)))
    with pytest.raises(IndexError):
        cache.append(np.ones((1, 4)))
    assert cache.read().shape == (1, 3, 4)


def test_zeros_stay_zeros_without_a_warning():
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        got = filled(np.stack([np.zeros((2, 4)), np.ones((2, 4))])).read()
    assert not got[:, 0].any() and np.allclose(got[:, 1], 1)


def test_the_cache_has_memory_of_its_own():
    v = np.ones((1, 4))
    cache = ByteCache(3, 1, 4)
    cache.append(v)
    v[:] = 9
    out = cache.read()
    assert np.allclose(out, 1)
    out[:] = 5
    assert np.allclose(cache.read(), 1)


def test_an_append_does_not_copy_the_whole_cache():
    cache = ByteCache(4000, 8, 64)
    v = np.ones((8, 64))
    tracemalloc.start()
    for _ in range(50):
        cache.append(v)
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    assert peak < 200_000
