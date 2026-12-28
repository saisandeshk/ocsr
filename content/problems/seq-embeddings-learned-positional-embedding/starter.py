import numpy as np


def place_vectors(table: np.ndarray, start: int, length: int) -> np.ndarray:
    """The rows of a table (places, d) for so many places from start on, (length, d)."""
    ...


def table_gradient(grad: np.ndarray, lengths: list[int], places: int) -> np.ndarray:
    """The gradient for each row of the table, (places, d).

    grad: (B, T, d), for the vector that each word got.
    lengths: how many words each text has.
    """
    ...
