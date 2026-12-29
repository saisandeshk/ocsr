import numpy as np


def with_ones(x: np.ndarray) -> np.ndarray:
    """(N, 2) to (N, 3), with a 1 behind each point."""
    return np.column_stack([x, np.ones(len(x))])


def centered(x: np.ndarray) -> np.ndarray:
    """The matrix (3, 3) that moves the mean of the points to 0
    and makes their mean distance from it the root of 2."""
    mx, my = x.mean(axis=0)
    s = np.sqrt(2) / np.linalg.norm(x - [mx, my], axis=1).mean()
    return np.array([[s, 0, -s * mx], [0, s, -s * my], [0, 0, 1]])


def fundamental(x1: np.ndarray, x2: np.ndarray) -> np.ndarray:
    """The matrix F with x2 F x1 = 0 for the same points in two pictures.

    x1, x2: (N, 2) with N of 8 or more. Returns (3, 3), of rank 2 and length 1.
    """
    if len(x1) < 8:
        raise ValueError("the method needs eight pairs of points")
    A, B = centered(x1), centered(x2)
    p, q = with_ones(x1) @ A.T, with_ones(x2) @ B.T
    rows = (q[:, :, None] * p[:, None, :]).reshape(-1, 9)
    F = np.linalg.svd(rows)[2][-1].reshape(3, 3)
    U, S, Vt = np.linalg.svd(F)
    F = B.T @ (U * [S[0], S[1], 0]) @ Vt @ A
    return F / np.linalg.norm(F)


def line_distance(F: np.ndarray, x1: np.ndarray, x2: np.ndarray) -> np.ndarray:
    """How far each x2 lies from the line on which its partner x1 puts it, in pixels.

    x1, x2: (N, 2). Returns (N,).
    """
    a, b, c = F @ with_ones(x1).T
    return np.abs(a * x2[:, 0] + b * x2[:, 1] + c) / np.hypot(a, b)
