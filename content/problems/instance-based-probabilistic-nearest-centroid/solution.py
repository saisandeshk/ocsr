from collections.abc import Sequence

import numpy as np


class NearestCentroid:
    """Knows for each class how many rows it had, and their sum."""

    def __init__(self):
        """Nothing is known yet."""
        self.sums: dict = {}
        self.counts: dict = {}

    def learn(self, X: np.ndarray, labels: Sequence) -> None:
        """Takes in rows (N, D) with their N labels, old ones or new ones."""
        for row, label in zip(X, labels):
            self.sums[label] = self.sums.get(label, 0.0) + row
            self.counts[label] = self.counts.get(label, 0) + 1

    def centroid(self, label) -> np.ndarray:
        """The mean of all rows of a class so far, (D,)."""
        return self.sums[label] / self.counts[label]

    def predict(self, X: np.ndarray) -> list:
        """The label of the nearest centroid for each row of X, (M, D)."""
        names = list(self.sums)
        C = np.array([self.centroid(name) for name in names])
        distances = ((X[:, None] - C) ** 2).sum(axis=2)
        return [names[i] for i in distances.argmin(axis=1)]
