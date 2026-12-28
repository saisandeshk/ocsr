import numpy as np


def stratified_folds(labels: np.ndarray, k: int, seed: int | None = None) -> np.ndarray:
    """The part, 0 to k - 1, of each row, with every class and all rows dealt evenly.

    labels, result: (N,).
    """
    ...
