import numpy as np


def common_shape(a: tuple[int, ...], b: tuple[int, ...]) -> tuple[int, ...] | None:
    """The shape that two shapes are broadcast to,
    or None if they do not go together."""
    ...


def mean_squared_error(prediction: np.ndarray, target: np.ndarray) -> float:
    """The mean squared difference of N pairs.

    Each side is (N,) or (N, 1), and anything else a ValueError.
    """
    ...
