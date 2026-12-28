import numpy as np


def compress(A: np.ndarray, keep: float) -> tuple[int, np.ndarray]:
    """The smallest number of layers that hold this share of the squared entries,
    and their sum. A: (M, N)."""
    ...
