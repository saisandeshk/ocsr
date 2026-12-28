import numpy as np


def embedding_forward(token_ids: np.ndarray, embedding_table: np.ndarray) -> np.ndarray:
    """The row of the table for each token.

    token_ids: any shape. embedding_table: (V, D). Returns (..., D).
    """
    if np.any(token_ids < 0):  # NumPy would count from the end
        raise IndexError("there is no token with a number below 0")
    return embedding_table[token_ids]
