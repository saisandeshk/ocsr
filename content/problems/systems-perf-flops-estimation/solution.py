from collections.abc import Callable

import numpy as np


class Counted(np.ndarray):
    """An array that notes the work that is done with it."""

    work = 0

    def __array_ufunc__(self, ufunc, method, *inputs, **kwargs):
        """Is called by NumPy instead of ufunc.method(*inputs, **kwargs),
        and returns the result."""
        plain = [np.asarray(x) if isinstance(x, Counted) else x for x in inputs]
        if "out" in kwargs:
            kwargs["out"] = tuple(np.asarray(x) for x in kwargs["out"])
        result = getattr(ufunc, method)(*plain, **kwargs)
        if method == "reduce":
            Counted.work += np.size(plain[0]) - np.size(result)
        elif ufunc is np.matmul:
            Counted.work += 2 * np.size(result) * np.shape(plain[0])[-1]
        else:
            Counted.work += np.size(result)
        return result.view(Counted) if isinstance(result, np.ndarray) else result


def count(f: Callable, *arrays: np.ndarray) -> tuple:
    """The result of f(*arrays), and the number of operations that it took."""
    Counted.work = 0
    result = f(*(np.array(a).view(Counted) for a in arrays))
    return np.asarray(result) if isinstance(result, Counted) else result, int(
        Counted.work
    )
