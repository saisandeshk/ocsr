import numpy as np


def squeeze(W: np.ndarray, n: int = 2, m: int = 4) -> tuple[np.ndarray, np.ndarray]:
    """The n largest weights of each group of m, and their places in the group.

    W: (R, C). Both: (R, C / m, n).
    """
    groups = W.reshape(len(W), -1, m)
    largest = np.argsort(-np.abs(groups), axis=-1, kind="stable")[..., :n]
    places = np.sort(largest, axis=-1).astype(np.uint8)
    return np.take_along_axis(groups, places, axis=-1), places


def product(
    values: np.ndarray, places: np.ndarray, x: np.ndarray, m: int = 4
) -> np.ndarray:
    """The matrix that was squeezed, times x: (C,) -> (R,),
    with only the products of the weights that were kept."""
    starts = m * np.arange(values.shape[1])[:, None]
    return (values * x[starts + places]).sum(axis=(1, 2))
