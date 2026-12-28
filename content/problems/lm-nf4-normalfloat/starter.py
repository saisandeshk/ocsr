from statistics import NormalDist

import numpy as np

quantile = NormalDist().inv_cdf


def nf4_levels() -> np.ndarray:
    """The 16 values that four bits stand for, in increasing order from -1 to 1."""
    ...


def nf4_quantize(w: np.ndarray, block: int) -> tuple[np.ndarray, np.ndarray]:
    """The number of the nearest level for each weight, (n,) as np.uint8,
    and a scale for each block, (n / block,)."""
    ...


def nf4_dequantize(codes: np.ndarray, scales: np.ndarray, block: int) -> np.ndarray:
    """The weights (n,) that the numbers and scales stand for."""
    ...
