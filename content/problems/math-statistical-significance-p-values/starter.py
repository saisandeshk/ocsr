import numpy as np


def bonferroni(p_values: np.ndarray, alpha: float = 0.05) -> np.ndarray:
    """Which of m tests count as a hit if each has to stay below alpha / m.

    Booleans, shape (m,).
    """
    ...


def holm(p_values: np.ndarray, alpha: float = 0.05) -> np.ndarray:
    """Which of m tests count as a hit, by Holm's rising limits.

    Booleans, shape (m,), in the order of the input.
    """
    ...
