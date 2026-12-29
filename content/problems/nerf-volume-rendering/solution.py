import numpy as np


def weights(density: np.ndarray, edges: np.ndarray) -> np.ndarray:
    """How much of what the eye sees comes from each piece of a ray.

    density: (R, S), edges: (R, S + 1), rising. Returns (R, S).
    """
    thickness = density * np.diff(edges, axis=1)
    left = np.exp(-np.cumsum(thickness, axis=1))  # behind each piece
    before = np.column_stack([np.ones(len(left)), left[:, :-1]])
    return before - left


def render(
    density: np.ndarray, color: np.ndarray, edges: np.ndarray, background: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """The color and the mean depth of each ray.

    density: (R, S), color: (R, S, 3), edges: (R, S + 1), background: (3,).
    Returns (R, 3) and (R,).
    """
    w = weights(density, edges)
    total = w.sum(axis=1)
    pixel = (w[:, :, None] * color).sum(axis=1) + (1 - total)[:, None] * background
    middle = (edges[:, 1:] + edges[:, :-1]) / 2
    depth = np.full(len(w), np.nan)
    np.divide((w * middle).sum(axis=1), total, out=depth, where=total > 0)
    return pixel, depth
