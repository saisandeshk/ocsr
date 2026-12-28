import numpy as np


def to_fp8(x: np.ndarray) -> np.ndarray:
    """The nearest number with 3 bits of digits, exponents from -6 to 8 and at most 448,
    for each entry."""
    exponent = np.maximum(np.frexp(x)[1] - 1, -6)
    step = 2.0**exponent / 8
    return np.clip(np.round(x / step) * step, -448, 448)


def quantize_blocks(W: np.ndarray, size: int) -> tuple[np.ndarray, np.ndarray]:
    """W, (M, N), rounded in blocks of size x size,
    and the scale of each block, (M / size, N / size)."""
    M, N = W.shape
    blocks = W.reshape(M // size, size, N // size, size)
    largest = np.abs(blocks).max(axis=(1, 3), keepdims=True)
    scales = np.where(largest > 0, largest / 448, 1.0)
    return (to_fp8(blocks / scales) * scales).reshape(M, N), scales[:, 0, :, 0]
