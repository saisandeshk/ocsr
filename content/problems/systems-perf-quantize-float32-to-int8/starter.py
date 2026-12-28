import numpy as np


def compute_scale_zero_point(x: np.ndarray, num_bits: int = 8) -> tuple[float, int]:
    """The height of a step, and the whole number that stands for 0."""
    ...


def quantize(x: np.ndarray, num_bits: int = 8) -> tuple[np.ndarray, float, int]:
    """The whole number for each value, int8 in the shape of x,
    the scale and the zero point."""
    ...
