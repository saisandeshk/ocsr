import numpy as np


def reach(W: np.ndarray, states: np.ndarray, grad: np.ndarray) -> np.ndarray:
    """The length of the gradient at the last state, one step before it,
    and so on, (T,).

    W: (n, n). states: (T, n), the states h_t. grad: (n,), the gradient at the last one.
    """
    ...


def memory(lengths: np.ndarray, share: float = 0.01) -> int | None:
    """The first number of steps after which less than this share of the first
    length is left."""
    ...


def clipped(grad: np.ndarray, limit: float) -> np.ndarray:
    """The gradient, shortened to the length `limit` if it is longer."""
    ...
