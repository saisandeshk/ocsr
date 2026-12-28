import numpy as np


def triplet_loss(Z: np.ndarray, triplets: np.ndarray, margin: float) -> float:
    """The mean loss of the triplets (a, p, n), (T, 3),
    which are row numbers of the points Z, (N, D)."""
    ...


def all_triplets(labels: np.ndarray) -> np.ndarray:
    """All (a, p, n) with a and p of one person and n of another, (T, 3).

    labels is (N,).
    """
    ...


def semi_hard(Z: np.ndarray, labels: np.ndarray, margin: float) -> np.ndarray:
    """For each pair (a, p) the closest n that is further than p,
    if it is within the margin, (T, 3)."""
    ...
