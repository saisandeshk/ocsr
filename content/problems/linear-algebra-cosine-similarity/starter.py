import numpy as np


def cosine_to_all(query: np.ndarray, rows: np.ndarray) -> np.ndarray:
    """The cosine similarity of the query, (D,), to each row of an array (N, D).

    Returns (N,).
    """
    ...


def most_similar(query: np.ndarray, rows: np.ndarray, k: int) -> np.ndarray:
    """The indexes of the k rows most similar to the query, the best one first.

    Returns (k,).
    """
    ...
