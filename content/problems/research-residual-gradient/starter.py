import numpy as np


def sizes(x: np.ndarray, matrices: np.ndarray, scale: float) -> np.ndarray:
    """The size (root of the mean square) of a vector (d,) at the start and after
    each block, (L + 1,)."""
    ...


def expected_sizes(blocks: int, scale: float) -> np.ndarray:
    """The same on average, for a vector of size 1 and random
    matrices, (blocks + 1,)."""
    ...


def scale_for(blocks: int, growth: float) -> float:
    """The scale with which the size grows by this factor over all blocks."""
    ...
