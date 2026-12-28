import numpy as np


def kappa(a: np.ndarray, b: np.ndarray) -> float:
    """How far two people, (N,) labels each, agree beyond chance:
    0 for chance, 1 for always."""
    chance = sum(np.mean(a == k) * np.mean(b == k) for k in np.unique(a))
    return float((np.mean(a == b) - chance) / (1 - chance)) if chance < 1 else 1.0


def weighted_kappa(a: np.ndarray, b: np.ndarray) -> float:
    """The same for grades, where a large difference counts more than a small one.

    a, b: (N,), numbers.
    """
    a, b = a.astype(float), b.astype(float)
    chance = np.mean((a[:, None] - b) ** 2)
    return float(1 - np.mean((a - b) ** 2) / chance) if chance > 0 else 1.0
