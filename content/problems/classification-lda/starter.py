import numpy as np


def lda_fit(X: np.ndarray, y: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(means, cov, shares) with the shapes (K, D), (D, D) and (K,).

    X: (N, D). y: (N,), labels 0 to K - 1.
    """
    ...


def lda_scores(
    X: np.ndarray, means: np.ndarray, cov: np.ndarray, shares: np.ndarray
) -> np.ndarray:
    """The score of each row for each class, (N, K). The largest one wins."""
    ...
