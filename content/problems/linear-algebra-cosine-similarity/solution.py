import numpy as np


def cosine_to_all(query: np.ndarray, rows: np.ndarray) -> np.ndarray:
    """The cosine similarity of the query, (D,), to each row of an array (N, D).

    Returns (N,).
    """
    lengths = np.linalg.norm(rows, axis=1) * np.linalg.norm(query)
    return np.clip(rows @ query / np.where(lengths == 0, 1, lengths), -1, 1)


def most_similar(query: np.ndarray, rows: np.ndarray, k: int) -> np.ndarray:
    """The indexes of the k rows most similar to the query, the best one first.

    Returns (k,).
    """
    return np.argsort(-cosine_to_all(query, rows), kind="stable")[:k]
