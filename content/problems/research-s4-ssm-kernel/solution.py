import numpy as np


def by_steps(a: np.ndarray, b: np.ndarray, c: np.ndarray, x: np.ndarray) -> np.ndarray:
    """The outputs of a layer with a state of N numbers, one after the other, (T,).

    a, b, c: (N,). x: (T,).
    """
    h, y = np.zeros(len(a)), np.empty(len(x))
    for t, value in enumerate(x):
        h = a * h + b * value
        y[t] = c @ h
    return y


def kernel(a: np.ndarray, b: np.ndarray, c: np.ndarray, T: int) -> np.ndarray:
    """How much an input adds to the output after 0, 1, ..., T - 1 steps, (T,)."""
    return (c * b) @ a[:, None] ** np.arange(T)


def by_filter(a: np.ndarray, b: np.ndarray, c: np.ndarray, x: np.ndarray) -> np.ndarray:
    """The same outputs as by_steps, computed all at once, (T,)."""
    T = len(x)
    product = np.fft.rfft(kernel(a, b, c, T), n=2 * T) * np.fft.rfft(x, n=2 * T)
    return np.fft.irfft(product, n=2 * T)[:T]
