import numpy as np


def sum_(a: np.ndarray, axis: int | None = None, keepdims: bool = False) -> np.ndarray:
    """The sum along an axis, which is gone afterwards or has length 1.

    Without an axis, the sum of all numbers.
    """
    ...


def mean_(a: np.ndarray, axis: int | None = None, keepdims: bool = False) -> np.ndarray:
    """The mean along an axis, in the shape that sum_ gives."""
    ...


def max_(a: np.ndarray, axis: int | None = None, keepdims: bool = False):
    """The largest numbers along an axis and their indices, as (values, indices),
    both in the shape that sum_ gives.

    Without an axis: the largest number of all, alone.
    """
    ...
