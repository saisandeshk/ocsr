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
    model = token_embedding_table, blocks_params, num_heads, tied, output_weight
    finished = np.zeros(len(token_ids), dtype=bool)
    for _ in range(num_new_tokens):
        logits = full_lm_forward(
            token_ids, *model, mask=build_causal_mask(token_ids.shape[1])
        )
        words = logits[:, -1].argmax(axis=-1)
        if end_token is not None:
            words = np.where(finished, end_token, words)
            finished = words == end_token
        token_ids = np.column_stack([token_ids, words])
        if finished.all():
            break
    return token_ids
