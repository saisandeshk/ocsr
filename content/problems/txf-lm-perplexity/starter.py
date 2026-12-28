import math

import numpy as np

from _load import load_solution

next_token_cross_entropy_loss = load_solution(
    "txf-lm-next-token-cross-entropy"
).next_token_cross_entropy_loss


def perplexity(loss: float) -> float:
    """The number of equally likely words that would give the same mean loss."""
    ...


def perplexity_from_logits(logits: np.ndarray, token_ids: np.ndarray) -> float:
    """The perplexity of a batch. logits: (..., T, V). token_ids: (..., T)."""
    ...


def corpus_perplexity(texts: list[tuple[np.ndarray, np.ndarray]]) -> float:
    """The perplexity of texts of different lengths,
    each a pair of logits (T, V) and token_ids (T,)."""
    ...
