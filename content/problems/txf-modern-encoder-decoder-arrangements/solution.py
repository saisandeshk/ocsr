import numpy as np

from _load import load_solution

transformer_block_forward = load_solution(
    "txf-block-assemble-full-block"
).transformer_block_forward
build_causal_mask = load_solution("seq-attention-causal-mask").build_causal_mask


def prefix_mask(seq_len: int, prefix: int) -> np.ndarray:
    """0 where position i may look at j: j is in the prefix or not later than i. -inf
    elsewhere. (seq_len, seq_len)."""
    mask = build_causal_mask(seq_len)
    mask[:, :prefix] = 0
    return mask


def prefix_block_forward(
    x: np.ndarray, num_heads: int, prefix: int, **block_params
) -> np.ndarray:
    """A block that reads the first positions and writes the others.

    x, result: (B, T, d).
    """
    return transformer_block_forward(
        x, num_heads, mask=prefix_mask(x.shape[1], prefix), **block_params
    )


def encoder_block_forward(x: np.ndarray, num_heads: int, **block_params) -> np.ndarray:
    """A block in which every position sees all others. x, result: (B, T, d)."""
    return prefix_block_forward(x, num_heads, x.shape[1], **block_params)


def decoder_block_forward(x: np.ndarray, num_heads: int, **block_params) -> np.ndarray:
    """A block in which no position sees a later one. x, result: (B, T, d)."""
    return prefix_block_forward(x, num_heads, 0, **block_params)
