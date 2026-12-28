import numpy as np


def embedding_forward(token_ids: np.ndarray, embedding_table: np.ndarray) -> np.ndarray:
    """The row of the table for each token.

    token_ids: any shape. embedding_table: (V, D). Returns (..., D).
    """
    ...
