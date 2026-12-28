from collections.abc import Iterable

import numpy as np


def collect(batches: Iterable[np.ndarray]) -> np.ndarray:
    """The mean of x x^T over all rows of all batches, (D, D). Each batch: (n, D)."""
    ...


def output_error(W: np.ndarray, W2: np.ndarray, H: np.ndarray) -> np.ndarray:
    """The mean squared change of each output if W is replaced by W2, (M,).

    W, W2: (M, D). H: (D, D).
    """
    ...
