import numpy as np


def covariance(quaternions: np.ndarray, sizes: np.ndarray) -> np.ndarray:
    """The covariances of spots with these sizes along their own axes, turned.

    quaternions: (N, 4) as (w, x, y, z), of any length above 0, sizes: (N, 3).
    Returns (N, 3, 3).
    """
    ...


def flatten(
    means: np.ndarray, covs: np.ndarray, K: np.ndarray, R: np.ndarray, t: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """The spots as a camera sees them: their middles and covariances in pixels.

    means: (N, 3), covs: (N, 3, 3), K: (3, 3), R: (3, 3), t: (3,).
    Returns (N, 2) and (N, 2, 2).
    """
    ...
