import numpy as np


def ambiguity_decomposition(
    predictions: np.ndarray, target: np.ndarray, shares: np.ndarray | None = None
) -> tuple[float, float, float]:
    """(error of the team, mean error of the members, ambiguity).

    predictions: (M, N). target: (N,). shares: (M,).
    """
    ...


def best_share(a: np.ndarray, b: np.ndarray, target: np.ndarray) -> float:
    """The share of b, from 0 to 1, with which (1 - s) * a + s * b has the smallest
    squared error. All (N,)."""
    ...
