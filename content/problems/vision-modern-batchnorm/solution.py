import numpy as np

from _load import load_solution

conv2d_multi_filter = load_solution("vision-conv-multi-filter").conv2d_multi_filter


def batch_norm2d(
    x: np.ndarray, gamma: np.ndarray, beta: np.ndarray, eps: float = 1e-5
) -> np.ndarray:
    """Each map with mean 0 and variance 1 over the whole batch,
    then scaled and shifted. x: (N, C, H, W)."""
    mean, var = (f(axis=(0, 2, 3), keepdims=True) for f in (x.mean, x.var))
    return gamma[:, None, None] * (x - mean) / np.sqrt(var + eps) + beta[:, None, None]


def fold(
    kernel: np.ndarray,
    bias: np.ndarray,
    gamma: np.ndarray,
    beta: np.ndarray,
    mean: np.ndarray,
    var: np.ndarray,
    eps: float = 1e-5,
) -> tuple[np.ndarray, np.ndarray]:
    """The kernel, (C, C_in, kH, kW), and the bias, (C,),
    of one convolution that does the work of both layers."""
    a = gamma / np.sqrt(var + eps)
    return a[:, None, None, None] * kernel, a * (bias - mean) + beta
