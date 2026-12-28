from collections.abc import Callable

import numpy as np

Function = Callable[[np.ndarray], np.ndarray | float]


def table(functions: list[Function], x: np.ndarray) -> np.ndarray:
    """A row for each x and a column for each function, (N, K)."""
    return np.column_stack([np.broadcast_to(f(x), x.shape) for f in functions])


def fit(functions: list[Function], x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """The weights, (K,), for which the mixture of the K functions comes closest to y.

    x, y: (N,).
    """
    A = table(functions, x)
    return np.linalg.solve(A.T @ A, A.T @ y)


def curve(functions: list[Function], w: np.ndarray, x: np.ndarray) -> np.ndarray:
    """The mixture of the functions with the weights w, (K,), at each x, (M,).

    Returns (M,).
    """
    return table(functions, x) @ w
