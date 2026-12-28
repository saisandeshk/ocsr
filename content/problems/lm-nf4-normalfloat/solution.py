from statistics import NormalDist

import numpy as np

quantile = NormalDist().inv_cdf


def nf4_levels() -> np.ndarray:
    """The 16 values that four bits stand for, in increasing order from -1 to 1."""
    above = [quantile(p) for p in np.linspace(0.9677083, 0.5, 9)[:-1]]
    below = [-quantile(p) for p in np.linspace(0.9677083, 0.5, 8)[:-1]]
    levels = np.sort([*below, 0.0, *above])
    return levels / levels[-1]


def nf4_quantize(w: np.ndarray, block: int) -> tuple[np.ndarray, np.ndarray]:
    """The number of the nearest level for each weight, (n,) as np.uint8,
    and a scale for each block, (n / block,)."""
    rows = w.reshape(-1, block)
    scales = np.abs(rows).max(axis=1)
    relative = rows / np.where(scales == 0, 1.0, scales)[:, None]
    codes = np.abs(relative[..., None] - nf4_levels()).argmin(axis=-1)
    return codes.ravel().astype(np.uint8), scales


def nf4_dequantize(codes: np.ndarray, scales: np.ndarray, block: int) -> np.ndarray:
    """The weights (n,) that the numbers and scales stand for."""
    return (nf4_levels()[codes].reshape(-1, block) * scales[:, None]).ravel()
