import numpy as np


def propagate(W: np.ndarray, Y: np.ndarray, alpha: float, steps: int) -> np.ndarray:
    """The scores of each point for each class, (N, K), after so many steps.

    W: (N, N), ties. Y: (N, K), labels.
    """
    ...


def settled(W: np.ndarray, Y: np.ndarray, alpha: float) -> np.ndarray:
    """The scores after infinitely many steps, (N, K)."""
    ...
