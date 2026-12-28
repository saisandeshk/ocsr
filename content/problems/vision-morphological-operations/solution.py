import numpy as np


def erode(mask: np.ndarray, k: int) -> np.ndarray:
    """1 where the whole k by k window is 1. mask: (H, W) with 0 and 1."""
    return _windows(mask, k).min(axis=(2, 3))


def dilate(mask: np.ndarray, k: int) -> np.ndarray:
    """1 where at least one pixel of the k by k window is 1.

    mask: (H, W) with 0 and 1.
    """
    return _windows(mask, k).max(axis=(2, 3))


def opening(mask: np.ndarray, k: int) -> np.ndarray:
    """The mask, (H, W), without everything that the window does not fit into."""
    return dilate(erode(mask, k), k)


def closing(mask: np.ndarray, k: int) -> np.ndarray:
    """The mask, (H, W), with all gaps filled that the window does not fit into."""
    r, (H, W) = k // 2, mask.shape
    return erode(dilate(np.pad(mask, r), k), k)[r : r + H, r : r + W]


def _windows(mask, k):
    return np.lib.stride_tricks.sliding_window_view(np.pad(mask, k // 2), (k, k))
