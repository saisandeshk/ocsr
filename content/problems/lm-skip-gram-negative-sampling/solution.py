import numpy as np


def skipgram_pairs(token_ids: list[int], window: int) -> list[tuple[int, int]]:
    """All pairs (center, context) with the context at most window places away,
    from left to right."""
    pairs = []
    for i, center in enumerate(token_ids):
        nearby = range(max(0, i - window), min(len(token_ids), i + window + 1))
        pairs += [(center, token_ids[j]) for j in nearby if j != i]
    return pairs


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
    v = W_in[center]
    real = (W_out[context] * v).sum(axis=1)
    random = np.einsum("bkd,bd->bk", W_out[negatives], v)
    losses = np.logaddexp(0, -real) + np.logaddexp(0, random).sum(axis=1)
    return float(losses.mean())
