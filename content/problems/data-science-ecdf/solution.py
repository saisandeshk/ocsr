import numpy as np


def share_up_to(x: np.ndarray, at: np.ndarray) -> np.ndarray:
    """The share of the values x, (N,), that are at most as large as each place
    of `at`, (K,)."""
    return np.searchsorted(np.sort(x), at, side="right") / len(x)


def largest_gap(x: np.ndarray, y: np.ndarray) -> tuple[float, float]:
    """The largest distance between the curves of x, (N,), and y, (M,),
    and the first place where it is."""
    places = np.union1d(x, y)
    gap = np.abs(share_up_to(x, places) - share_up_to(y, places))
    where = np.argmax(gap > gap.max() - 1e-12)
    return float(gap[where]), float(places[where])
