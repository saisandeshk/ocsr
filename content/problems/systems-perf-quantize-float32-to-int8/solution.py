import numpy as np


def compute_scale_zero_point(x: np.ndarray, num_bits: int = 8) -> tuple[float, int]:
    """The height of a step, and the whole number that stands for 0."""
    lowest, highest = -(2 ** (num_bits - 1)), 2 ** (num_bits - 1) - 1
    low, high = min(0.0, float(x.min())), max(0.0, float(x.max()))
    scale = (high - low) / (highest - lowest) or 1.0
    return scale, round(lowest - low / scale)


def quantize(x: np.ndarray, num_bits: int = 8) -> tuple[np.ndarray, float, int]:
    """The whole number for each value, int8 in the shape of x,
    the scale and the zero point."""
    scale, zero_point = compute_scale_zero_point(x, num_bits)
    q = np.round(x / scale + zero_point)
    return (
        np.clip(q, -(2 ** (num_bits - 1)), 2 ** (num_bits - 1) - 1).astype(np.int8),
        scale,
        zero_point,
    )
