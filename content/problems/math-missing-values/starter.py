import numpy as np


class Filler:
    """Fills gaps with the medians of the training table,
    and adds columns that say where the gaps were."""

    def fit(self, X: np.ndarray) -> "Filler":
        """Remembers the median of each column and which columns have gaps.

        X: (N, D).
        """
        ...

    def transform(self, X: np.ndarray) -> np.ndarray:
        """The table without gaps, and a column of 0 and 1 for each one that had
        gaps in training."""
        ...
