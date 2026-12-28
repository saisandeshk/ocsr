import numpy as np


def make_tensor(data, dtype: type | None = None) -> np.ndarray:
    """An array of the numbers in data, a number or a nested list.

    Floats become float32 unless dtype says otherwise.
    """
    ...


def zeros(shape: tuple[int, ...], dtype: type | None = None) -> np.ndarray:
    """Zeros in this shape, float32 unless dtype says otherwise."""
    ...


def ones(shape: tuple[int, ...], dtype: type | None = None) -> np.ndarray:
    """Ones in this shape, float32 unless dtype says otherwise."""
    ...


def arange(
    start: float, stop: float, step: float = 1, dtype: type | None = None
) -> np.ndarray:
    """start, start + step, and so on, without stop.

    The type follows the same rule as in make_tensor.
    """
    ...
