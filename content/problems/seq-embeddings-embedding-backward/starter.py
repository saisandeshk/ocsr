import numpy as np


def embedding_backward(
    grad_output: np.ndarray, token_ids: np.ndarray, vocab_size: int
) -> np.ndarray:
    """The gradient for the whole table.

    grad_output: (..., D). token_ids: (...). Returns (vocab_size, D).
    """
    ...
