import numpy as np


def box_width(x: np.ndarray) -> float:
    """The width for the boxes of a histogram of x, (N,),
    after Freedman and Diaconis."""
    q1, q3 = np.percentile(x, [25, 75])
    return 2 * (q3 - q1) / np.cbrt(len(x))


def histogram(x: np.ndarray, width: float) -> tuple[np.ndarray, np.ndarray]:
    """The edges, (K + 1,), at whole multiples of the width,
    and how many values are in each box, (K,)."""
    box = np.floor(x / width).astype(int)
    counts = np.bincount(box - box.min())
    return width * np.arange(box.min(), box.max() + 2), counts
