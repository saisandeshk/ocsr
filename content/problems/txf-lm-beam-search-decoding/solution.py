import numpy as np

from _load import load_solution

full_lm_forward = load_solution("txf-lm-full-forward-pass").full_lm_forward
build_causal_mask = load_solution("seq-attention-causal-mask").build_causal_mask


def _next_log_probs(token_ids: np.ndarray, *model) -> np.ndarray:
    """log p of every word behind every position, (B, T, V)."""
    logits = full_lm_forward(
        token_ids, *model, mask=build_causal_mask(token_ids.shape[1])
    )
    logits = logits - logits.max(axis=-1, keepdims=True)
    return logits - np.log(np.exp(logits).sum(axis=-1, keepdims=True))


def sequence_log_prob(
    token_ids: np.ndarray,
    token_embedding_table: np.ndarray,
    blocks_params: list[dict],
    num_heads: int,
    tied: bool,
    output_weight: np.ndarray | None,
) -> float:
    """log p of all words of a text (1, T) but the first,
    each given the words before it."""
    log_p = _next_log_probs(
        token_ids, token_embedding_table, blocks_params, num_heads, tied, output_weight
    )[0]
    return float(log_p[np.arange(len(log_p) - 1), token_ids[0, 1:]].sum())


def beam_search_decode(
    token_ids: np.ndarray,
    token_embedding_table: np.ndarray,
    blocks_params: list[dict],
    num_heads: int,
    tied: bool,
    output_weight: np.ndarray | None,
    num_new_tokens: int,
    beam_width: int,
) -> np.ndarray:
    """The best continuation of a text (1, T) that a search with beam_width beams
    finds, (1, T + num_new_tokens)."""
    model = token_embedding_table, blocks_params, num_heads, tied, output_weight
    beams, scores = token_ids, np.zeros(1)
    for _ in range(num_new_tokens):
        candidates = scores[:, None] + _next_log_probs(beams, *model)[:, -1]
        best = np.argsort(-candidates, axis=None)[:beam_width]
        rows, words = np.unravel_index(best, candidates.shape)
        beams, scores = np.column_stack([beams[rows], words]), candidates[rows, words]
    return beams[:1]
