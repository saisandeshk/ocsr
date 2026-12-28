import numpy as np


def importance(X: np.ndarray) -> np.ndarray:
    """The mean absolute value of each input, (D,). X: (N, D)."""
    ...


def rounded(W: np.ndarray, s: np.ndarray, levels: int = 7) -> np.ndarray:
    """The weights that are used if column j is multiplied by s[j], rounded row by row,
    and divided again. (M, D)."""
    ...


def best_power(
    W: np.ndarray, X: np.ndarray, powers: list[float], levels: int = 7
) -> float:
    """The power p for which s = importance ** p disturbs the outputs
    X @ W.T the least."""
    ...
