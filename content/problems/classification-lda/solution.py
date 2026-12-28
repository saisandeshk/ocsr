import numpy as np


def lda_fit(X: np.ndarray, y: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(means, cov, shares) with the shapes (K, D), (D, D) and (K,).

    X: (N, D). y: (N,), labels 0 to K - 1.
    """
    counts = np.bincount(y)
    means = np.array([X[y == k].mean(axis=0) for k in range(len(counts))])
    apart = X - means[y]
    return means, apart.T @ apart / (len(X) - len(counts)), counts / len(X)


def lda_scores(
    X: np.ndarray, means: np.ndarray, cov: np.ndarray, shares: np.ndarray
) -> np.ndarray:
    """The score of each row for each class, (N, K). The largest one wins."""
    W = np.linalg.solve(cov, means.T)
    return X @ W - 0.5 * (means.T * W).sum(axis=0) + np.log(shares)
