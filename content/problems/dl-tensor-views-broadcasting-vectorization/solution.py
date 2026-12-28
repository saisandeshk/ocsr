import numpy as np


def standardize_columns(arr: np.ndarray, eps: float = 1e-8) -> np.ndarray:
    """Each column moved to mean 0 and divided by its standard deviation plus eps.

    arr: (rows, cols). The result has the same shape.
    """
    mean, std = (
        arr.mean(axis=0),
        arr.std(axis=0),
    )  # both (cols,), which broadcasts over the rows
    return (arr - mean) / (std + eps)
