import numpy as np


def reshape(a: np.ndarray, shape: tuple[int, ...]) -> np.ndarray:
    """The numbers of a, in the same order, in another shape. One length may be -1."""
    ...


def permute(a: np.ndarray, dims: tuple[int, ...]) -> np.ndarray:
    """The axes of a in another order: axis d of the result is axis dims[d] of a."""
    ...


def transpose(a: np.ndarray, dim0: int, dim1: int) -> np.ndarray:
    """a with the axes dim0 and dim1 exchanged, and all others where they were."""
    ...
