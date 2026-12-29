import numpy as np


def fast(x: np.ndarray) -> np.ndarray:
    """The discrete Fourier transform of an array whose length is a power of two."""
    x = np.asarray(x, complex)
    if len(x) == 1:
        return x
    even, odd = fast(x[::2]), fast(x[1::2])
    turned = np.exp(-2j * np.pi * np.arange(len(odd)) / len(x)) * odd
    return np.concatenate([even + turned, even - turned])


def back(y: np.ndarray) -> np.ndarray:
    """The array whose transform is y."""
    return np.conj(fast(np.conj(y))) / len(y)


def product(p: list[int], q: list[int]) -> list[int]:
    """The coefficients of the product of two polynomials."""
    length = len(p) + len(q) - 1
    size = 1 << (length - 1).bit_length()
    values = [fast(np.pad(np.asarray(x, float), (0, size - len(x)))) for x in (p, q)]
    found = back(values[0] * values[1])[:length]
    return [int(c) for c in np.rint(found.real)]
