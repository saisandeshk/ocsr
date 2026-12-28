import numpy as np
from numpy.lib.stride_tricks import as_strided


def stretch(a: np.ndarray, shape: tuple[int, ...]) -> np.ndarray:
    """A view of a with this shape, as broadcasting sees it.

    Raises a ValueError if it does not fit.
    """
    new = len(shape) - a.ndim
    if new < 0:
        raise ValueError(
            f"an array with {a.ndim} axes does not fit into the shape {shape}"
        )
    strides = [0] * new
    for length, stride, want in zip(a.shape, a.strides, shape[new:]):
        if length not in (1, want):
            raise ValueError(f"the shape {a.shape} cannot be stretched to {shape}")
        strides.append(stride if length == want else 0)
    return as_strided(a, shape, strides)
