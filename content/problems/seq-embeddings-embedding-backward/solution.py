import numpy as np


def embedding_backward(
    grad_output: np.ndarray, token_ids: np.ndarray, vocab_size: int
) -> np.ndarray:
    """The gradient for the whole table.

    grad_output: (..., D). token_ids: (...). Returns (vocab_size, D).
    """
    grad_table = np.zeros((vocab_size, grad_output.shape[-1]))
    np.add.at(
        grad_table, token_ids, grad_output
    )  # += would keep only one of several additions to a row
    return grad_table
