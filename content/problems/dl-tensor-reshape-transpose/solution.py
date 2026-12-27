import math

import numpy as np


def reshape(a: np.ndarray, shape: tuple[int, ...]) -> np.ndarray:
    """The numbers of a, in the same order, in another shape. One length may be -1."""
    return a.reshape(shape)


def permute(a: np.ndarray, dims: tuple[int, ...]) -> np.ndarray:
    """The axes of a in another order: axis d of the result is axis dims[d] of a."""
    steps = [math.prod(a.shape[d + 1 :]) for d in range(a.ndim)]
    position = np.array(0)
    for d in dims:  # each axis of the result adds its own steps to all positions so far
        position = position[..., None] + np.arange(a.shape[d]) * steps[d]
    return a.reshape(-1)[position]


def transpose(a: np.ndarray, dim0: int, dim1: int) -> np.ndarray:
    """a with the axes dim0 and dim1 exchanged, and all others where they were."""
    dims = list(range(a.ndim))
    dims[dim0], dims[dim1] = dims[dim1], dims[dim0]
    return permute(a, dims)
