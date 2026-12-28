import numpy as np


def token_losses(logits: np.ndarray, token_ids: np.ndarray) -> np.ndarray:
    """-log p of the next word at each position that has one.

    (..., T, V) and (..., T) to (..., T-1).
    """
    scores, answers = logits[..., :-1, :], token_ids[..., 1:, None]
    scores = scores - scores.max(axis=-1, keepdims=True)
    log_total = np.log(np.exp(scores).sum(axis=-1))
    return log_total - np.take_along_axis(scores, answers, axis=-1)[..., 0]


def next_token_cross_entropy_loss(logits: np.ndarray, token_ids: np.ndarray) -> float:
    """The mean loss over all positions of all texts that have a next word."""
    return float(token_losses(logits, token_ids).mean())
