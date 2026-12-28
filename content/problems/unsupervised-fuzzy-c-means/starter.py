import numpy as np


def memberships(X: np.ndarray, centers: np.ndarray, m: float = 2.0) -> np.ndarray:
    """How much each point belongs to each group, (N, K), with rows that add up to 1.

    X: (N, D). centers: (K, D).
    """
    ...


def fuzzy_c_means(
    X: np.ndarray, centers: np.ndarray, m: float = 2.0, rounds: int = 100
) -> tuple[np.ndarray, np.ndarray]:
    """(centers, memberships) with the shapes (K, D) and (N, K) after so many rounds."""
    ...
