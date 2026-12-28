import itertools

import numpy as np


def street(X: np.ndarray, y: np.ndarray, w: np.ndarray) -> tuple[float, float]:
    """(width, b) of the empty strip at a right angle to w, (2,).

    X: (N, 2). y: (N,), -1 or 1.
    """
    ...


def widest_street(X: np.ndarray, y: np.ndarray) -> tuple[np.ndarray, float, float]:
    """(u, b, width) of the widest strip that separates the classes.

    u: (2,), of length 1.
    """
    ...
