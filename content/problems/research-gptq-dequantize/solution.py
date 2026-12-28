import numpy as np


def importance(X: np.ndarray) -> np.ndarray:
    """The mean absolute value of each input, (D,). X: (N, D)."""
    return np.abs(X).mean(axis=0)


def rounded(W: np.ndarray, s: np.ndarray, levels: int = 7) -> np.ndarray:
    """The weights that are used if column j is multiplied by s[j], rounded row by row,
    and divided again. (M, D)."""
    large = W * s
    scale = np.abs(large).max(axis=1, keepdims=True) / levels
    return scale * np.rint(large / scale) / s


def best_power(
    W: np.ndarray, X: np.ndarray, powers: list[float], levels: int = 7
) -> float:
    """The power p for which s = importance ** p disturbs the outputs
    X @ W.T the least."""
    s = importance(X)
    return min(
        powers, key=lambda p: np.mean((X @ (rounded(W, s**p, levels) - W).T) ** 2)
    )
