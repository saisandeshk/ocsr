import numpy as np


def _balanced(W: np.ndarray) -> np.ndarray:
    """The ties divided by the roots of what both ends have in total, (N, N)."""
    root = np.sqrt(W.sum(axis=1))
    return W / (root[:, None] * root)


def propagate(W: np.ndarray, Y: np.ndarray, alpha: float, steps: int) -> np.ndarray:
    """The scores of each point for each class, (N, K), after so many steps.

    W: (N, N), ties. Y: (N, K), labels.
    """
    S, F = _balanced(W), Y.astype(float)
    for _ in range(steps):
        F = alpha * S @ F + (1 - alpha) * Y
    return F


def settled(W: np.ndarray, Y: np.ndarray, alpha: float) -> np.ndarray:
    """The scores after infinitely many steps, (N, K)."""
    return np.linalg.solve(np.eye(len(W)) - alpha * _balanced(W), (1 - alpha) * Y)
