import numpy as np


def shares(sizes: np.ndarray, temperature: float) -> np.ndarray:
    """The share of each source, (S,), in proportion to its size to the power
    of 1 / temperature."""
    ...


def plan(
    sizes: np.ndarray, temperature: float, total: float, most: float
) -> np.ndarray:
    """How many tokens to take from each source, (S,).

    None is read more than `most` times.
    """
    ...
