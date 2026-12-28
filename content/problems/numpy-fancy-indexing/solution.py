import numpy as np


def top_k(scores: np.ndarray, k: int) -> tuple[np.ndarray, np.ndarray]:
    """The indexes and the values of the k largest scores of each row, the best first.

    scores: (B, V). Both (B, k).
    """
    # Stable, so that equal scores keep the order of their indexes.
    indexes = np.argsort(-scores, axis=1, kind="stable")[:, :k]
    return indexes, np.take_along_axis(scores, indexes, axis=1)
