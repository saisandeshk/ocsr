import numpy as np


def project(
    K: np.ndarray, R: np.ndarray, t: np.ndarray, points: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """Where points of the world land in the picture, and how far in front they are.

    K: (3, 3), R: (3, 3), t: (3,), points: (N, 3).
    Returns the pixels (N, 2) and the depths (N,).
    """
    ...


def rays(
    K: np.ndarray, R: np.ndarray, t: np.ndarray, pixels: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """The lines in the world on which everything lies that these pixels can show.

    pixels: (N, 2). Returns the place of the camera (3,) and one direction
    of length 1 for each pixel (N, 3).
    """
    ...
