import numpy as np


def gaussian_log_likelihood(
    x: np.ndarray, mean: np.ndarray, variance: np.ndarray
) -> float:
    """ln p(x) for independent normal columns. x, mean, variance: (D,)."""
    return float(
        (-0.5 * np.log(2 * np.pi * variance) - (x - mean) ** 2 / (2 * variance)).sum()
    )


def gaussian_nb_fit(
    X: np.ndarray, y: np.ndarray
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(shares, means, variances) with the shapes (K,), (K, D) and (K, D).

    X: (N, D). y: (N,), classes from 0.
    """
    shares = np.bincount(y) / len(y)
    groups = [X[y == k] for k in range(len(shares))]
    means = np.array([group.mean(axis=0) for group in groups])
    variances = np.array([group.var(axis=0) for group in groups])
    return shares, means, variances + 1e-9 * X.var(axis=0).max()


def gaussian_nb_predict(
    X: np.ndarray, shares: np.ndarray, means: np.ndarray, variances: np.ndarray
) -> np.ndarray:
    """The most likely class for each row, (N,). X: (N, D)."""
    fits = -0.5 * np.log(2 * np.pi * variances) - (X[:, None] - means) ** 2 / (
        2 * variances
    )
    return (np.log(shares) + fits.sum(axis=2)).argmax(axis=1)
