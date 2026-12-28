import numpy as np


def sizes(x: np.ndarray, matrices: np.ndarray, scale: float) -> np.ndarray:
    """The size (root of the mean square) of a vector (d,) at the start and after
    each block, (L + 1,)."""
    result = [rms(x)]
    for W in matrices:
        x = x + scale * W @ x / rms(x)
        result.append(rms(x))
    return np.array(result)


def rms(x: np.ndarray) -> float:
    return np.sqrt(np.mean(x**2))


def expected_sizes(blocks: int, scale: float) -> np.ndarray:
    """The same on average, for a vector of size 1 and random
    matrices, (blocks + 1,)."""
    return np.sqrt(1 + np.arange(blocks + 1) * scale**2)


def scale_for(blocks: int, growth: float) -> float:
    """The scale with which the size grows by this factor over all blocks."""
    return float(np.sqrt((growth**2 - 1) / blocks))
