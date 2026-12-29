import numpy as np


def covariance(quaternions: np.ndarray, sizes: np.ndarray) -> np.ndarray:
    """The covariances of spots with these sizes along their own axes, turned.

    quaternions: (N, 4) as (w, x, y, z), of any length above 0, sizes: (N, 3).
    Returns (N, 3, 3).
    """
    w, x, y, z = (quaternions / np.linalg.norm(quaternions, axis=1, keepdims=True)).T
    R = np.array(
        [
            [1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)],
            [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)],
            [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)],
        ]
    ).transpose(2, 0, 1)
    M = R * sizes[:, None, :]
    return M @ M.transpose(0, 2, 1)


def flatten(
    means: np.ndarray, covs: np.ndarray, K: np.ndarray, R: np.ndarray, t: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """The spots as a camera sees them: their middles and covariances in pixels.

    means: (N, 3), covs: (N, 3, 3), K: (3, 3), R: (3, 3), t: (3,).
    Returns (N, 2) and (N, 2, 2).
    """
    camera = means @ R.T + t
    depth = camera[:, 2:]
    pixels = (camera @ K.T)[:, :2] / depth
    J = np.repeat(K[None, :2], len(means), axis=0)
    J[:, :, 2] -= pixels
    M = J / depth[:, :, None] @ R
    return pixels, M @ covs @ M.transpose(0, 2, 1)
