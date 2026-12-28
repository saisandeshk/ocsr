import numpy as np


def omp(D: np.ndarray, y: np.ndarray, k: int) -> np.ndarray:
    """x, (d,), with at most k entries that are not 0 and D x close to y.

    D: (n, d), columns of length 1. y: (n,).
    """
    x, chosen, rest = np.zeros(D.shape[1]), [], y
    for _ in range(k):
        if np.linalg.norm(rest) <= 1e-10 * np.linalg.norm(y):
            break
        match = np.abs(D.T @ rest)
        match[chosen] = -1
        chosen.append(int(match.argmax()))
        weights = np.linalg.lstsq(D[:, chosen], y, rcond=None)[0]
        rest = y - D[:, chosen] @ weights
        x[chosen] = weights
    return x
