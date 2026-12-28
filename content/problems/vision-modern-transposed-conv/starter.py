import numpy as np


def conv_transpose2d(x: np.ndarray, kernel: np.ndarray, stride: int = 1) -> np.ndarray:
    """Every number of x, (H, W), paints the kernel, (kH, kW).

    Returns ((H-1) stride + kH, (W-1) stride + kW).
    """
    ...


def coverage(n: int, k: int, stride: int) -> np.ndarray:
    """How many of n patches of length k cover each place, ((n - 1) * stride + k,)."""
    ...
