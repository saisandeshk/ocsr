import numpy as np


def seeded_kmeans(
    X: np.ndarray, seeds: np.ndarray, rounds: int = 100, keep: bool = True
) -> tuple[np.ndarray, np.ndarray]:
    """(labels, centers) with the shapes (N,) and (K, D).

    X: (N, D). seeds: (N,), a group, or -1 for unmarked.
    """
    ...
