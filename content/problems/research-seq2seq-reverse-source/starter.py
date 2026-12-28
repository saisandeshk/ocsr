import numpy as np


def encoder_batch(sentences: list[list[int]], pad: int = 0) -> np.ndarray:
    """The sentences turned around, with filler on the left, (N, S),
    where S is the length of the longest."""
    ...


def distances(align: np.ndarray, S: int, turned: bool) -> np.ndarray:
    """The steps between reading source word align[j] and writing target word j,
    for each j. align: (T,). Returns (T,)."""
    ...
