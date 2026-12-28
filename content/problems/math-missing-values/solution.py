import warnings

import numpy as np


class Filler:
    """Fills gaps with the medians of the training table,
    and adds columns that say where the gaps were."""

    def fit(self, X: np.ndarray) -> "Filler":
        """Remembers the median of each column and which columns have gaps.

        X: (N, D).
        """
        with warnings.catch_warnings():
            warnings.simplefilter(
                "ignore", RuntimeWarning
            )  # a column without a single value
            self.medians = np.nan_to_num(np.nanmedian(X, axis=0))
        self.with_gaps = np.flatnonzero(np.isnan(X).any(axis=0))
        return self

    def transform(self, X: np.ndarray) -> np.ndarray:
        """The table without gaps, and a column of 0 and 1 for each one that had
        gaps in training."""
        gaps = np.isnan(X)
        return np.hstack([np.where(gaps, self.medians, X), gaps[:, self.with_gaps]])
