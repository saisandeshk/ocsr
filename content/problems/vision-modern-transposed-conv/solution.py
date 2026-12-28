import numpy as np


def conv_transpose2d(x: np.ndarray, kernel: np.ndarray, stride: int = 1) -> np.ndarray:
    """Every number of x, (H, W), paints the kernel, (kH, kW).

    Returns ((H-1) stride + kH, (W-1) stride + kW).
    """
    (H, W), (kH, kW) = x.shape, kernel.shape
    out = np.zeros(((H - 1) * stride + kH, (W - 1) * stride + kW))
    for i, j in np.ndindex(H, W):
        out[i * stride : i * stride + kH, j * stride : j * stride + kW] += (
            x[i, j] * kernel
        )
    return out


def coverage(n: int, k: int, stride: int) -> np.ndarray:
    """How many of n patches of length k cover each place, ((n - 1) * stride + k,)."""
    return conv_transpose2d(np.ones((n, 1)), np.ones((k, 1)), stride)[:, 0].astype(int)
