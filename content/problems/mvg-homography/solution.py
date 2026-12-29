import numpy as np


def apply(H: np.ndarray, points: np.ndarray) -> np.ndarray:
    """Where a homography (3, 3) takes points of the plane, (N, 2) to (N, 2)."""
    moved = np.column_stack([points, np.ones(len(points))]) @ H.T
    return moved[:, :2] / moved[:, 2:]


def centered(points: np.ndarray) -> np.ndarray:
    """The matrix (3, 3) that moves the mean of the points to 0
    and makes their mean distance from it the root of 2."""
    mx, my = points.mean(axis=0)
    s = np.sqrt(2) / np.linalg.norm(points - [mx, my], axis=1).mean()
    return np.array([[s, 0, -s * mx], [0, s, -s * my], [0, 0, 1]])


def homography(src: np.ndarray, dst: np.ndarray) -> np.ndarray:
    """The homography that takes each point of src to its partner in dst.

    src, dst: (N, 2) with N of 4 or more. Returns (3, 3), with a 1 at the lower right.
    """
    if len(src) < 4:
        raise ValueError("a homography needs four pairs of points")
    A, B = centered(src), centered(dst)
    p = np.column_stack([apply(A, src), np.ones(len(src))])
    u, v = apply(B, dst).T[:, :, None]
    none = np.zeros_like(p)
    rows = np.vstack([np.hstack([p, none, -u * p]), np.hstack([none, p, -v * p])])
    H = np.linalg.svd(rows)[2][-1].reshape(3, 3)
    H = np.linalg.inv(B) @ H @ A
    return H / H[2, 2]
