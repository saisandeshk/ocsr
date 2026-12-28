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
    ...


def groups_from(
    X: np.ndarray, r: np.ndarray
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Shares (K,), means (K, d) and covariances (K, d, d) from the points (N, d),
    weighted by r, (N, K)."""
    ...
