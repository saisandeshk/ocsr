import numpy as np
from numpy.lib.stride_tricks import as_strided


def stretch(a: np.ndarray, shape: tuple[int, ...]) -> np.ndarray:
    """A view of a with this shape, as broadcasting sees it.

    Raises a ValueError if it does not fit.
    """
    ...
