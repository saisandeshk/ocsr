import numpy as np


def share_after(throws: np.ndarray) -> np.ndarray:
    """The share of heads after each throw of each game.

    throws: (G, N), True for heads. Returns (G, N).
    """
    ...


def lead_after(throws: np.ndarray) -> np.ndarray:
    """How many more heads than tails there have been after each throw, (G, N),
    whole numbers."""
    ...
