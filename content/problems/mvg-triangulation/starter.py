import numpy as np


def triangulate(cameras: np.ndarray, pixels: np.ndarray) -> np.ndarray:
    """The points in the world that several cameras see at these pixels.

    cameras: (M, 3, 4), pixels: (M, N, 2) with nan where a point is not seen.
    Returns (N, 3), with nan for points that fewer than two cameras see.
    """
    ...


def errors(cameras: np.ndarray, points: np.ndarray, pixels: np.ndarray) -> np.ndarray:
    """How many pixels lie between where each camera should see a point
    and where it does.

    cameras: (M, 3, 4), points: (N, 3), pixels: (M, N, 2). Returns (M, N).
    """
    ...
