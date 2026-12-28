import numpy as np


def speeds(dim: int, base: float = 10000.0) -> np.ndarray:
    """By how much each pair of numbers turns for each word, in radians, (dim / 2,).

    The fastest comes first.
    """
    ...


def read_place(angles: np.ndarray, dim: int, base: float = 10000.0) -> int:
    """The place of a word from where all of its hands point, (dim / 2,),
    each up to 0.2 off."""
    ...
