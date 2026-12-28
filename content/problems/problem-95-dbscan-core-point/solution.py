import numpy as np


def kinds_of_points(X: np.ndarray, eps: float, min_points: int) -> list[str]:
    """For each row of X, (N, d), "core", "border" or "noise"."""
    near = np.sqrt(((X[:, None] - X[None]) ** 2).sum(axis=-1)) <= eps
    core = near.sum(axis=1) >= min_points
    beside = near[:, core].any(axis=1)
    return np.where(core, "core", np.where(beside, "border", "noise")).tolist()
