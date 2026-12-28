import numpy as np


def share_after(throws: np.ndarray) -> np.ndarray:
    """The share of heads after each throw of each game.

    throws: (G, N), True for heads. Returns (G, N).
    """
    return np.cumsum(throws, axis=1) / np.arange(1, throws.shape[1] + 1)


def lead_after(throws: np.ndarray) -> np.ndarray:
    """How many more heads than tails there have been after each throw, (G, N),
    whole numbers."""
    return 2 * np.cumsum(throws, axis=1) - np.arange(1, throws.shape[1] + 1)
