import numpy as np


def mix_columns(A: np.ndarray, x: np.ndarray) -> np.ndarray:
    """A times x, as a mixture of the columns of A. A: (M, D). x: (D,). Returns (M,)."""
    total = np.zeros(len(A))
    for j, amount in enumerate(x):
        if amount != 0:
            total += amount * A[:, j]
    return total


def after_change(y: np.ndarray, A: np.ndarray, j: int, delta: float) -> np.ndarray:
    """The new A times x after x[j] has grown by delta.

    y: (M,), the output before. A: (M, D). Returns (M,).
    """
    return y + delta * A[:, j]
