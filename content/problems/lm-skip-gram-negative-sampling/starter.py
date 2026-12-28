import numpy as np


def skipgram_pairs(token_ids: list[int], window: int) -> list[tuple[int, int]]:
    """All pairs (center, context) with the context at most window places away,
    from left to right."""
    ...


def sgns_loss(
    W_in: np.ndarray,
    W_out: np.ndarray,
    center: np.ndarray,
    context: np.ndarray,
    negatives: np.ndarray,
) -> float:
    """The mean loss of B pairs.

    W_in, W_out: (V, d). center, context: (B,). negatives: (B, K).
    """
    ...
