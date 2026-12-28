import numpy as np


def erode(mask: np.ndarray, k: int) -> np.ndarray:
    """1 where the whole k by k window is 1. mask: (H, W) with 0 and 1."""
    ...


def dilate(mask: np.ndarray, k: int) -> np.ndarray:
    """1 where at least one pixel of the k by k window is 1.

    mask: (H, W) with 0 and 1.
    """
    ...


def opening(mask: np.ndarray, k: int) -> np.ndarray:
    """The mask, (H, W), without everything that the window does not fit into."""
    ...


def closing(mask: np.ndarray, k: int) -> np.ndarray:
    """The mask, (H, W), with all gaps filled that the window does not fit into."""
    ...
