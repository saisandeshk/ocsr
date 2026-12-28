import numpy as np


def encode(
    categories: np.ndarray, y: np.ndarray, asked: np.ndarray, m: float
) -> np.ndarray:
    """For each category that is asked, the mean of y over its rows,
    with m average rows added. y: (N,)."""
    ...


def encode_training(
    categories: np.ndarray, y: np.ndarray, fold: np.ndarray, m: float
) -> np.ndarray:
    """The number for each training row, (N,),
    learned only from the rows of the other folds. fold: (N,)."""
    ...
