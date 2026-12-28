import math

import numpy as np

from _load import load_solution

next_token_cross_entropy_loss = load_solution(
    "txf-lm-next-token-cross-entropy"
).next_token_cross_entropy_loss


def perplexity(loss: float) -> float:
    """The number of equally likely words that would give the same mean loss."""
    return math.exp(loss)


def perplexity_from_logits(logits: np.ndarray, token_ids: np.ndarray) -> float:
    """The perplexity of a batch. logits: (..., T, V). token_ids: (..., T)."""
    return perplexity(next_token_cross_entropy_loss(logits, token_ids))


def corpus_perplexity(texts: list[tuple[np.ndarray, np.ndarray]]) -> float:
    """The perplexity of texts of different lengths,
    each a pair of logits (T, V) and token_ids (T,)."""
    counts = [len(token_ids) - 1 for _, token_ids in texts]
    total = sum(
        n * next_token_cross_entropy_loss(*text) for n, text in zip(counts, texts)
    )
    return perplexity(total / sum(counts))
