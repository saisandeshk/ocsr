import numpy as np


def learn_scale(X: np.ndarray, how: str = "standard") -> tuple[np.ndarray, np.ndarray]:
    """What to subtract from each column and what to divide it by.
    how: "standard", "minmax" or "robust".

    X: (N, D). Both results (D,).
    """
    ...


def apply_scale(X: np.ndarray, shift: np.ndarray, width: np.ndarray) -> np.ndarray:
    """The table with each column shifted and divided."""
    ...
