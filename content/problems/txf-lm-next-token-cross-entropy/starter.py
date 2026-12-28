import numpy as np


def token_losses(logits: np.ndarray, token_ids: np.ndarray) -> np.ndarray:
    """-log p of the next word at each position that has one.

    (..., T, V) and (..., T) to (..., T-1).
    """
    ...


def next_token_cross_entropy_loss(logits: np.ndarray, token_ids: np.ndarray) -> float:
    """The mean loss over all positions of all texts that have a next word."""
    ...
