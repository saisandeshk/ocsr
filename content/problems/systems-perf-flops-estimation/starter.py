from collections.abc import Callable

import numpy as np


class Counted(np.ndarray):
    """An array that notes the work that is done with it."""

    def __array_ufunc__(self, ufunc, method, *inputs, **kwargs):
        """Is called by NumPy instead of ufunc.method(*inputs, **kwargs),
        and returns the result."""
        ...


def count(f: Callable, *arrays: np.ndarray) -> tuple:
    """The result of f(*arrays), and the number of operations that it took."""
    ...
