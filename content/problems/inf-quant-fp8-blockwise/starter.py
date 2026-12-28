import numpy as np


def to_fp8(x: np.ndarray) -> np.ndarray:
    """The nearest number with 3 bits of digits, exponents from -6 to 8 and at most 448,
    for each entry."""
    ...


def quantize_blocks(W: np.ndarray, size: int) -> tuple[np.ndarray, np.ndarray]:
    """W, (M, N), rounded in blocks of size x size,
    and the scale of each block, (M / size, N / size)."""
    ...
