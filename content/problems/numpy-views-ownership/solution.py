import numpy as np


def held(a: np.ndarray) -> int:
    """How many bytes this array keeps alive: the size of the one that
    owns the memory."""
    while isinstance(a.base, np.ndarray):
        a = a.base
    return a.nbytes


def slim(a: np.ndarray) -> np.ndarray:
    """The array itself if it needs at least half of the memory that it holds,
    otherwise a copy."""
    return a if 2 * a.nbytes >= held(a) else a.copy()
