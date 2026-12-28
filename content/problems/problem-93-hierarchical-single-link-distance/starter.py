import numpy as np


def join_closest(
    X: np.ndarray, clusters: int, link: str
) -> tuple[np.ndarray, list[float]]:
    """Joins the two closest clusters until so many are left.

    X: (N, d). Returns labels (N,) and the distances.
    """
    ...
