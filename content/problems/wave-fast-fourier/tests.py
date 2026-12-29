import time
from contextlib import contextmanager
from unittest import mock

import numpy as np
from _load import load_solution

mod = load_solution(__file__)
convolve = np.convolve


@contextmanager
def by_hand():
    """Switches off what is ready made."""

    def no(*_, **__):
        raise AssertionError("write the transform yourself")

    ready = [
        mock.patch.object(np.fft, name, no)
        for name in (
            "fft",
            "ifft",
            "rfft",
            "irfft",
            "fftn",
            "ifftn",
            "fft2",
            "ifft2",
            "hfft",
            "ihfft",
        )
    ]
    ready += [
        mock.patch.object(np, name, no) for name in ("convolve", "correlate", "polymul")
    ]
    for one in ready:
        one.start()
    try:
        yield
    finally:
        for one in ready:
            one.stop()


def fast(x):
    with by_hand():
        return mod.fast(x)


def back(y):
    with by_hand():
        return mod.back(y)


def product(p, q):
    with by_hand():
        return mod.product(p, q)


def by_definition(x):
    n = np.arange(len(x))
    return np.exp(-2j * np.pi * np.outer(n, n) / len(x)) @ x


def some(seed, n):
    rng = np.random.default_rng(seed)
    return rng.normal(size=n) + 1j * rng.normal(size=n)


def test_the_transform_by_its_definition():
    for n in (1, 2, 4, 8, 64, 512):
        x = some(n, n)
        assert np.allclose(fast(x), by_definition(x))
        assert np.allclose(fast(list(x.real)), by_definition(x.real))


def test_a_single_wave_gives_a_single_peak():
    n = np.arange(32)
    for k in (0, 1, 5, 31):
        want = np.zeros(32)
        want[k] = 32
        assert np.allclose(fast(np.exp(2j * np.pi * k * n / 32)), want)


def test_the_way_back_gives_the_same_numbers():
    for n in (1, 2, 16, 1024):
        x = some(n, n)
        assert np.allclose(back(fast(x)), x) and np.allclose(fast(back(x)), x)


def test_the_energy_is_kept():
    x = some(3, 256)
    assert np.isclose(np.sum(np.abs(fast(x)) ** 2), 256 * np.sum(np.abs(x) ** 2))


def test_products_of_short_polynomials():
    assert product([1, 1], [1, -1]) == [1, 0, -1] and product([7], [-3]) == [-21]
    rng = np.random.default_rng(4)
    for _ in range(50):
        p = rng.integers(-1000, 1001, rng.integers(1, 40)).tolist()
        q = rng.integers(-1000, 1001, rng.integers(1, 40)).tolist()
        found = product(p, q)
        assert found == convolve(p, q).tolist() and all(type(c) is int for c in found)


def test_long_products_are_exact():
    # (1000 + 1000 x + ... )² has the coefficients 10**6 · 1, 2, 3, ..., 3, 2, 1.
    n = 50_000
    start = time.thread_time()
    found = product([1000] * n, [1000] * n)
    assert time.thread_time() - start < 2
    assert found == [10**6 * min(k, 2 * n - k) for k in range(1, 2 * n)]


def test_many_numbers_in_a_second():
    x = some(5, 2**17)
    start = time.thread_time()
    y = fast(x)
    assert time.thread_time() - start < 1
    k = 12345
    assert np.isclose(
        y[k], np.sum(x * np.exp(-2j * np.pi * k * np.arange(2**17) / 2**17))
    )
