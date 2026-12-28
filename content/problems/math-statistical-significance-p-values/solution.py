import numpy as np


def bonferroni(p_values: np.ndarray, alpha: float = 0.05) -> np.ndarray:
    """Which of m tests count as a hit if each has to stay below alpha / m.

    Booleans, shape (m,).
    """
    return p_values <= alpha / max(len(p_values), 1)


def holm(p_values: np.ndarray, alpha: float = 0.05) -> np.ndarray:
    """Which of m tests count as a hit, by Holm's rising limits.

    Booleans, shape (m,), in the order of the input.
    """
    m = len(p_values)
    order = np.argsort(p_values)
    passed = p_values[order] <= alpha / np.arange(m, 0, -1)
    hits = np.empty(m, dtype=bool)
    hits[order] = np.logical_and.accumulate(passed)
    return hits
