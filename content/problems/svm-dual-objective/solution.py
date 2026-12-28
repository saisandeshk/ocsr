import itertools

import numpy as np


def dual_objective(alpha: np.ndarray, y: np.ndarray, K: np.ndarray) -> float:
    """W(alpha), which the machine maximizes. alpha, y: (N,). K: (N, N)."""
    v = alpha * y
    return float(alpha.sum() - 0.5 * v @ K @ v)


def improve_pair(
    alpha: np.ndarray, y: np.ndarray, K: np.ndarray, C: float, i: int, j: int
) -> np.ndarray:
    """A copy of alpha with the best allowed values for the rows i and j,
    while all others stay."""
    alpha = alpha.copy()
    eta = K[i, i] + K[j, j] - 2 * K[i, j]
    if eta <= 1e-12:
        return alpha
    miss = K[[i, j]] @ (alpha * y) - y[[i, j]]
    best = alpha[j] + y[j] * (miss[0] - miss[1]) / eta
    if y[i] == y[j]:
        total = alpha[i] + alpha[j]
        low, high = max(0.0, total - C), min(C, total)
    else:
        apart = alpha[j] - alpha[i]
        low, high = max(0.0, apart), min(C, C + apart)
    change = np.clip(best, low, high) - alpha[j]
    alpha[j] += change
    alpha[i] -= y[i] * y[j] * change
    return alpha


def smo(y: np.ndarray, K: np.ndarray, C: float, sweeps: int) -> np.ndarray:
    """alpha, (N,), after so many rounds through all pairs of rows, from zeros."""
    alpha = np.zeros(len(y))
    for _ in range(sweeps):
        for i, j in itertools.combinations(range(len(y)), 2):
            alpha = improve_pair(alpha, y, K, C, i, j)
    return alpha
