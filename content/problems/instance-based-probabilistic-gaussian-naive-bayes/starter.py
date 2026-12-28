import numpy as np


def gaussian_log_likelihood(
    x: np.ndarray, mean: np.ndarray, variance: np.ndarray
) -> float:
    """ln p(x) for independent normal columns. x, mean, variance: (D,)."""
    ...


def gaussian_nb_fit(
    X: np.ndarray, y: np.ndarray
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(shares, means, variances) with the shapes (K,), (K, D) and (K, D).

    X: (N, D). y: (N,), classes from 0.
    """
    ...


def gaussian_nb_predict(
    X: np.ndarray, shares: np.ndarray, means: np.ndarray, variances: np.ndarray
) -> np.ndarray:
    """The most likely class for each row, (N,). X: (N, D)."""
    ...
