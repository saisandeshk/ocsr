import numpy as np


def make_lm_windows(
    token_ids: np.ndarray, block_size: int, stride: int
) -> tuple[np.ndarray, np.ndarray]:
    """Windows of block_size tokens, one every stride tokens,
    and the same windows one token later.

    Returns (X, Y), both (windows, block_size).
    """
    starts = np.arange(
        0, len(token_ids) - block_size, stride
    )  # the last target has to exist
    places = starts[:, None] + np.arange(block_size)
    return token_ids[places], token_ids[places + 1]
