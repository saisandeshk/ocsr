import numpy as np


def by_steps(a: np.ndarray, b: np.ndarray, c: np.ndarray, x: np.ndarray) -> np.ndarray:
    """The outputs of a layer with a state of N numbers, one after the other, (T,).

    a, b, c: (N,). x: (T,).
    """
    ...


def kernel(a: np.ndarray, b: np.ndarray, c: np.ndarray, T: int) -> np.ndarray:
    """How much an input adds to the output after 0, 1, ..., T - 1 steps, (T,)."""
    ...


def by_filter(a: np.ndarray, b: np.ndarray, c: np.ndarray, x: np.ndarray) -> np.ndarray:
    """The same outputs as by_steps, computed all at once, (T,)."""
    ...
