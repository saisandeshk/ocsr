import numpy as np

from _load import load_solution

gaussian_log_density = load_solution(
    "problem-97-gaussian-log-likelihood"
).gaussian_log_density


def responsibilities(
    X: np.ndarray, shares: np.ndarray, means: np.ndarray, covs: np.ndarray
) -> tuple[np.ndarray, float]:
    """How much each point belongs to each group, (N, K),
    and the log-likelihood of all points. X: (N, d)."""
    densities = [gaussian_log_density(X, mean, cov) for mean, cov in zip(means, covs)]
    logs = np.log(shares) + np.column_stack(densities)
    largest = logs.max(axis=1, keepdims=True)
    parts = np.exp(logs - largest)
    total = parts.sum(axis=1, keepdims=True)
    return parts / total, float((largest + np.log(total)).sum())


def groups_from(
    X: np.ndarray, r: np.ndarray
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Shares (K,), means (K, d) and covariances (K, d, d) from the points (N, d),
    weighted by r, (N, K)."""
    counts = r.sum(axis=0)
    means = r.T @ X / counts[:, None]
    covs = []
    for weights, mean, count in zip(r.T, means, counts):
        apart = X - mean
        covs.append(apart.T @ (weights[:, None] * apart) / count)
    return counts / len(X), means, np.array(covs)
