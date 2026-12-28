import numpy as np

from _load import load_solution

full_lm_forward = load_solution("txf-lm-full-forward-pass").full_lm_forward
build_causal_mask = load_solution("seq-attention-causal-mask").build_causal_mask


def greedy_decode(
    token_ids: np.ndarray,
    token_embedding_table: np.ndarray,
    blocks_params: list[dict],
    num_heads: int,
    tied: bool,
    output_weight: np.ndarray | None,
    num_new_tokens: int,
    end_token: int | None = None,
) -> np.ndarray:
    """The texts (B, T) with at most num_new_tokens more words,
    each the best one at its time."""
    ...
