import numpy as np


def triangulate(cameras: np.ndarray, pixels: np.ndarray) -> np.ndarray:
    """The points in the world that several cameras see at these pixels.

    cameras: (M, 3, 4), pixels: (M, N, 2) with nan where a point is not seen.
    Returns (N, 3), with nan for points that fewer than two cameras see.
    """
    seen = ~np.isnan(pixels).any(axis=2)
    rows = pixels[..., None] * cameras[:, None, 2:] - cameras[:, None, :2]
    rows = np.where(seen[..., None, None], rows, 0)  # (M, N, 2, 4)
    rows = rows.transpose(1, 0, 2, 3).reshape(len(seen.T), -1, 4)
    X = np.linalg.svd(rows)[2][:, -1]
    points = X[:, :3] / X[:, 3:]
    points[seen.sum(axis=0) < 2] = np.nan
    return points


def errors(cameras: np.ndarray, points: np.ndarray, pixels: np.ndarray) -> np.ndarray:
    """How many pixels lie between where each camera should see a point
    and where it does.

    cameras: (M, 3, 4), points: (N, 3), pixels: (M, N, 2). Returns (M, N).
    """
    flat = np.column_stack([points, np.ones(len(points))])
    image = flat @ cameras.transpose(0, 2, 1)
    return np.linalg.norm(image[..., :2] / image[..., 2:] - pixels, axis=2)
