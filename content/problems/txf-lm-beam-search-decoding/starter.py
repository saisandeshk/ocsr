import numpy as np

from _load import load_solution

full_lm_forward = load_solution("txf-lm-full-forward-pass").full_lm_forward
build_causal_mask = load_solution("seq-attention-causal-mask").build_causal_mask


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
    ...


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
    ...
