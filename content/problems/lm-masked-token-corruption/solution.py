import numpy as np


def mask_tokens(
    ids: np.ndarray,
    mask_id: int,
    vocab_size: int,
    special_ids: set[int],
    rng: np.random.Generator,
    mask_prob: float = 0.15,
) -> tuple[np.ndarray, np.ndarray]:
    """What BERT reads, and what it has to say.

    ids, inputs, labels: any shape, all the same.
    """
    chosen = (rng.random(ids.shape) < mask_prob) & ~np.isin(ids, list(special_ids))
    labels = np.where(chosen, ids, -100)

    case = rng.random(ids.shape)
    replaced = chosen & (case >= 0.8) & (case < 0.9)
    inputs = np.where(chosen & (case < 0.8), mask_id, ids)
    inputs[replaced] = rng.integers(0, vocab_size, ids.shape)[replaced]
    return inputs, labels
