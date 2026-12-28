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
    ...
