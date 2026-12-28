from typing import Callable

import numpy as np

from _load import load_solution

embedding_forward = load_solution(
    "seq-embeddings-token-embedding-lookup"
).embedding_forward
sinusoidal_positional_encoding = load_solution(
    "research-sinusoidal-positional-encoding"
).sinusoidal_positional_encoding
stack_transformer_blocks = load_solution(
    "txf-block-stack-blocks"
).stack_transformer_blocks
init_blocks = load_solution("txf-block-stack-blocks").init_blocks
compute_output_logits = load_solution("txf-lm-weight-tying").compute_output_logits


def full_lm_forward(
    token_ids: np.ndarray,
    token_embedding_table: np.ndarray,
    blocks_params: list[dict],
    num_heads: int,
    tied: bool,
    output_weight: np.ndarray | None = None,
    mask: np.ndarray | None = None,
) -> np.ndarray:
    """Scores for the next word at every position, (B, T, V), from token numbers (B, T).

    The table: (V, d).
    """
    T, d = token_ids.shape[-1], token_embedding_table.shape[-1]
    x = embedding_forward(
        token_ids, token_embedding_table
    ) + sinusoidal_positional_encoding(T, d)
    x = stack_transformer_blocks(x, num_heads, blocks_params, mask=mask)
    return compute_output_logits(x, token_embedding_table, tied, output_weight)


def sees_the_future(
    forward: Callable[[np.ndarray], np.ndarray], token_ids: np.ndarray, vocab_size: int
) -> bool:
    """Whether another word changes the logits at a position before it.

    forward: (B, T) to (B, T, V).
    """
    before = forward(token_ids)
    for t in range(1, token_ids.shape[1]):
        changed = token_ids.copy()
        changed[:, t] = (changed[:, t] + 1) % vocab_size
        if not np.allclose(forward(changed)[:, :t], before[:, :t]):
            return True
    return False
