import numpy as np


def _typed(array: np.ndarray, dtype: type | None) -> np.ndarray:
    """The array in the type that was asked for.

    Without one, floats become float32 and the rest stays.
    """
    if dtype is None:
        dtype = np.float32 if np.issubdtype(array.dtype, np.floating) else array.dtype
    return array.astype(dtype)


def make_tensor(data, dtype: type | None = None) -> np.ndarray:
    """An array of the numbers in data, a number or a nested list.

    Floats become float32 unless dtype says otherwise.
    """
    return _typed(np.array(data), dtype)


def zeros(shape: tuple[int, ...], dtype: type | None = None) -> np.ndarray:
    """Zeros in this shape, float32 unless dtype says otherwise."""
    return _typed(np.zeros(shape), dtype)


def ones(shape: tuple[int, ...], dtype: type | None = None) -> np.ndarray:
    """Ones in this shape, float32 unless dtype says otherwise."""
    return _typed(np.ones(shape), dtype)


def arange(
    start: float, stop: float, step: float = 1, dtype: type | None = None
) -> np.ndarray:
    """start, start + step, and so on, without stop.

    The type follows the same rule as in make_tensor.
    """
    return _typed(np.arange(start, stop, step), dtype)
