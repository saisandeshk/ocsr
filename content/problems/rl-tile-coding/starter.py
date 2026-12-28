import numpy as np


def active_tiles(
    state: np.ndarray, low: np.ndarray, high: np.ndarray, n: int, T: int
) -> np.ndarray:
    """The numbers of the tiles on which the state lies, one of each grid, (T,).

    state, low, high: (D,).
    """
    ...


def update(w: np.ndarray, tiles: np.ndarray, target: float, alpha: float) -> float:
    """Moves the sum of w[tiles] by the part alpha towards the target, in place.

    Returns the sum from before.
    """
    ...
