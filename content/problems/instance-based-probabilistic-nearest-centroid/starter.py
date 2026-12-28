from collections.abc import Sequence

import numpy as np


class NearestCentroid:
    """Knows for each class how many rows it had, and their sum."""

    def __init__(self):
        """Nothing is known yet."""
        ...

    def learn(self, X: np.ndarray, labels: Sequence) -> None:
        """Takes in rows (N, D) with their N labels, old ones or new ones."""
        ...

    def centroid(self, label) -> np.ndarray:
        """The mean of all rows of a class so far, (D,)."""
        ...

    def predict(self, X: np.ndarray) -> list:
        """The label of the nearest centroid for each row of X, (M, D)."""
        ...
