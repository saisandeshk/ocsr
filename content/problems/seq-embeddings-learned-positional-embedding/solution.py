import numpy as np


def place_vectors(table: np.ndarray, start: int, length: int) -> np.ndarray:
    """The rows of a table (places, d) for so many places from start on, (length, d)."""
    if start + length > len(table):
        raise ValueError(
            f"place {start + length - 1} is past the {len(table)} rows of the table"
        )
    return table[start : start + length]


def table_gradient(grad: np.ndarray, lengths: list[int], places: int) -> np.ndarray:
    """The gradient for each row of the table, (places, d).

    grad: (B, T, d), for the vector that each word got.
    lengths: how many words each text has.
    """
    _, T, d = grad.shape
    real = np.arange(T) < np.array(lengths)[:, None]
    result = np.zeros((places, d))
    result[:T] = np.where(real[..., None], grad, 0.0).sum(axis=0)
    return result
