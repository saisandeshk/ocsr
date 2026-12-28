from collections.abc import Callable

import numpy as np

Function = Callable[[np.ndarray], np.ndarray | float]


def fit(functions: list[Function], x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """The weights, (K,), for which the mixture of the K functions comes closest to y.

    x, y: (N,).
    """
    ...


def curve(functions: list[Function], w: np.ndarray, x: np.ndarray) -> np.ndarray:
    """The mixture of the functions with the weights w, (K,), at each x, (M,).

    Returns (M,).
    """
    ...
