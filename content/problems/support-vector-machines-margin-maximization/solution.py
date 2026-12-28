import itertools

import numpy as np


def street(X: np.ndarray, y: np.ndarray, w: np.ndarray) -> tuple[float, float]:
    """(width, b) of the empty strip at a right angle to w, (2,).

    X: (N, 2). y: (N,), -1 or 1.
    """
    position = X @ w / np.linalg.norm(w)
    start, end = position[y == -1].max(), position[y == 1].min()
    return float(end - start), float(-(start + end) / 2)


def widest_street(X: np.ndarray, y: np.ndarray) -> tuple[np.ndarray, float, float]:
    """(u, b, width) of the widest strip that separates the classes.

    u: (2,), of length 1.
    """
    best = (np.zeros(2), 0.0, -np.inf)
    for i, j in itertools.combinations(range(len(X)), 2):
        apart = X[j] - X[i]
        across = apart if y[i] != y[j] else np.array([-apart[1], apart[0]])
        for w in (across, -across):
            width, b = street(X, y, w)
            if width > best[2]:
                best = (w / np.linalg.norm(w), b, width)
    return best
