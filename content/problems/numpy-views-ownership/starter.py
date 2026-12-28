import numpy as np


def held(a: np.ndarray) -> int:
    """How many bytes this array keeps alive: the size of the one that
    owns the memory."""
    ...


def slim(a: np.ndarray) -> np.ndarray:
    """The array itself if it needs at least half of the memory that it holds,
    otherwise a copy."""
    ...
