import numpy as np


def _along(a: np.ndarray, axis: int | None) -> np.ndarray:
    """a with this axis in front, to walk along it.

    Without an axis, all numbers one after the other.
    """
    return a.reshape(-1) if axis is None else np.moveaxis(a, axis, 0)


def _shaped(
    result: np.ndarray, a: np.ndarray, axis: int | None, keepdims: bool
) -> np.ndarray:
    """The result, with a length of 1 where an axis has gone if that is wanted."""
    if not keepdims:
        return result
    return (
        np.reshape(result, (1,) * a.ndim)
        if axis is None
        else np.expand_dims(result, axis)
    )


def sum_(a: np.ndarray, axis: int | None = None, keepdims: bool = False) -> np.ndarray:
    """The sum along an axis, which is gone afterwards or has length 1.

    Without an axis, the sum of all numbers.
    """
    total = 0  # and not the first part: 0 + True is 1, but True + True is True
    for part in _along(a, axis):
        total = total + part
    return _shaped(total, a, axis, keepdims)


def mean_(a: np.ndarray, axis: int | None = None, keepdims: bool = False) -> np.ndarray:
    """The mean along an axis, in the shape that sum_ gives."""
    return sum_(a, axis, keepdims) / (a.size if axis is None else a.shape[axis])


def max_(a: np.ndarray, axis: int | None = None, keepdims: bool = False):
    """The largest numbers along an axis and their indices, as (values, indices),
    both in the shape that sum_ gives.

    Without an axis: the largest number of all, alone.
    """
    parts = _along(a, axis)
    best, where = parts[0], np.zeros(parts.shape[1:], dtype=np.int64)
    for i, part in enumerate(parts):
        better = part > best
        best, where = np.where(better, part, best), np.where(better, i, where)
    if axis is None:
        return best
    return _shaped(best, a, axis, keepdims), _shaped(where, a, axis, keepdims)
