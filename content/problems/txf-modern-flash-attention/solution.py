import numpy as np


def flash_attention(
    query: np.ndarray,
    key: np.ndarray,
    value: np.ndarray,
    block_size: int,
    mask: np.ndarray | None = None,
) -> np.ndarray:
    """The output of attention, computed over one block of keys after another.

    query: (..., T_q, d_k). key: (..., T_k, d_k). value: (..., T_k, d_v).
    mask: fits (..., T_q, T_k), is added.
    """
    largest = np.full(
        (*query.shape[:-1], 1), -np.inf
    )  # of the scores seen so far, for each query
    total = np.zeros_like(largest)
    output = np.zeros((*query.shape[:-1], value.shape[-1]))

    for start in range(0, key.shape[-2], block_size):
        block = slice(start, start + block_size)
        scores = (
            query @ np.swapaxes(key[..., block, :], -2, -1) / np.sqrt(query.shape[-1])
        )
        if mask is not None:
            scores = scores + mask[..., block]

        before = largest
        largest = np.maximum(before, scores.max(axis=-1, keepdims=True))
        shift = np.where(
            np.isfinite(largest), largest, 0
        )  # a query may have seen nothing yet
        correction = np.exp(before - shift)
        e = np.exp(scores - shift)
        total = correction * total + e.sum(axis=-1, keepdims=True)
        output = correction * output + e @ value[..., block, :]

    return output / total
