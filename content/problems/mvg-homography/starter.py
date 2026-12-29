import numpy as np


def apply(H: np.ndarray, points: np.ndarray) -> np.ndarray:
    """Where a homography (3, 3) takes points of the plane, (N, 2) to (N, 2)."""
    ...


def homography(src: np.ndarray, dst: np.ndarray) -> np.ndarray:
    """The homography that takes each point of src to its partner in dst.

    src, dst: (N, 2) with N of 4 or more. Returns (3, 3), with a 1 at the lower right.
    """
    ...
