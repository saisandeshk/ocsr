import numpy as np


def active_tiles(
    state: np.ndarray, low: np.ndarray, high: np.ndarray, n: int, T: int
) -> np.ndarray:
    """The numbers of the tiles on which the state lies, one of each grid, (T,).

    state, low, high: (D,).
    """
    z = n * (np.clip(state, low, high) - low) / (high - low)
    number = np.arange(T)
    for along in z:
        number = number * (n + 1) + np.floor(along + np.arange(T) / T).astype(int)
    return number


def update(w: np.ndarray, tiles: np.ndarray, target: float, alpha: float) -> float:
    """Moves the sum of w[tiles] by the part alpha towards the target, in place.

    Returns the sum from before.
    """
    guess = float(w[tiles].sum())
    w[tiles] += alpha * (target - guess) / len(tiles)
    return guess
